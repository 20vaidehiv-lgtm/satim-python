from typing import TYPE_CHECKING, Any

from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import QuerySet
from django.http import Http404, HttpRequest, HttpResponse, HttpResponseRedirect
from django.template.response import TemplateResponse
from django.urls import URLPattern, path, reverse
from django.utils.decorators import method_decorator

from satim.django.forms import RefundForm
from satim.django.models import Payment, Refund
from satim.errors import SatimApiError, SatimError

if TYPE_CHECKING:  # these classes take their model only for the type checker
    _PaymentAdmin = admin.ModelAdmin[Payment]
    _RefundInline = admin.TabularInline[Refund, Payment]
else:
    _PaymentAdmin = admin.ModelAdmin
    _RefundInline = admin.TabularInline


class ProblemFilter(admin.SimpleListFilter):
    title = "problem"
    parameter_name = "problem"

    def lookups(self, request: HttpRequest, model_admin: Any) -> list[tuple[str, str]]:
        return [("yes", "Yes"), ("no", "No")]

    def queryset(self, request: HttpRequest, queryset: QuerySet[Payment]) -> QuerySet[Payment]:
        if self.value() == "yes":
            return queryset.exclude(problem="")
        return queryset.filter(problem="") if self.value() == "no" else queryset


class RefundInline(_RefundInline):
    model = Refund
    fields = readonly_fields = ("created_at", "amount", "state", "user", "note")
    extra = 0
    can_delete = False

    def has_add_permission(self, request: HttpRequest, obj: Any = None) -> bool:
        return False

    def has_change_permission(self, request: HttpRequest, obj: Any = None) -> bool:
        return False

    def has_view_permission(self, request: HttpRequest, obj: Any = None) -> bool:
        return request.user.has_perm("satim.view_payment")


@admin.register(Payment)
class PaymentAdmin(_PaymentAdmin):
    """Payments are read here, never edited: they change when SATIM says so."""

    list_display = (
        "order_number",
        "reference",
        "amount",
        "refunded_amount",
        "state",
        "created_at",
        "has_no_problem",
    )
    list_filter = ("state", ProblemFilter, "created_at")
    search_fields = ("order_number", "order_id", "reference", "approval_code")
    date_hierarchy = "created_at"
    actions = ("check_payments",)
    inlines = (RefundInline,)
    exclude = ("token", "form_url")
    change_form_template = "admin/satim/payment/change_form.html"

    @admin.display(boolean=True, description="OK", ordering="problem")
    def has_no_problem(self, payment: Payment) -> bool:
        return not payment.problem

    def has_add_permission(self, request: HttpRequest) -> bool:
        return False

    def has_change_permission(self, request: HttpRequest, obj: Any = None) -> bool:
        return False

    def has_delete_permission(self, request: HttpRequest, obj: Any = None) -> bool:
        return False

    def has_view_permission(self, request: HttpRequest, obj: Any = None) -> bool:
        return request.user.has_perm("satim.view_payment")

    @admin.action(description="Check with SATIM", permissions=["view"])
    def check_payments(self, request: HttpRequest, queryset: QuerySet[Payment]) -> None:
        for payment in queryset:
            if not self._check(request, payment):
                text = "SATIM does not answer: the next payments were not checked"
                self.message_user(request, text, messages.ERROR)
                break

    def get_urls(self) -> list[URLPattern]:
        manage = self.admin_site.admin_view(self.manage_view)
        return [
            path("<int:pk>/manage/", manage, name="satim_payment_manage"),
            *super().get_urls(),
        ]

    # A refund must be saved before SATIM is called, even with ATOMIC_REQUESTS.
    @method_decorator(transaction.non_atomic_requests)
    def manage_view(self, request: HttpRequest, pk: int) -> HttpResponse:
        """Check a payment with SATIM, refund it, or settle a refund without a clear answer."""
        if not self.has_view_permission(request):
            raise PermissionDenied
        payment = Payment.objects.filter(pk=pk).first()
        if payment is None:
            raise Http404("Unknown payment")
        can_refund = request.user.has_perm("satim.refund_payment")
        form = RefundForm(payment=payment)

        if request.method == "POST":
            action = request.POST.get("action")
            if action == "check":
                self._check(request, payment)
                return self._back(payment)
            if not can_refund:
                raise PermissionDenied
            if action in ("done", "not_done"):
                self._settle(request, payment, is_done=action == "done")
                return self._back(payment)
            form = RefundForm(request.POST, payment=payment)
            if form.is_valid():
                self._refund(request, payment, form)
                return self._back(payment)
            if form.has_error("left"):  # the form is out of date: show a new one
                self.message_user(request, str(form.errors["left"][0]), messages.ERROR)
                return self._back(payment)

        context = {
            **self.admin_site.each_context(request),
            "title": f"Payment {payment}",
            "opts": self.opts,
            "payment": payment,
            "form": form,
            "can_refund": can_refund,
            "unclear": payment.refunds.filter(state=Refund.State.SENT).first(),
        }
        return TemplateResponse(request, "admin/satim/payment/manage.html", context)

    def _back(self, payment: Payment) -> HttpResponse:
        name = f"{self.admin_site.name}:satim_payment_manage"
        return HttpResponseRedirect(reverse(name, args=[payment.pk]))

    def _check(self, request: HttpRequest, payment: Payment) -> bool:
        """Returns `False` if SATIM does not answer."""
        try:
            payment.sync()
        except SatimError as error:
            self.message_user(request, f"{payment}: {error}", messages.ERROR)
            return isinstance(error, SatimApiError)
        if payment.problem:
            self.message_user(request, f"{payment}: {payment.problem}", messages.WARNING)
        else:
            state = payment.get_state_display()
            self.message_user(request, f"{payment}: {state}", messages.SUCCESS)
        return True

    def _refund(self, request: HttpRequest, payment: Payment, form: RefundForm) -> None:
        amount = form.cleaned_data["amount"]
        try:
            payment.refund(amount, user=request.user)  # type: ignore[arg-type]
        except SatimApiError as error:
            self._note(request, payment, f"Refund of {amount} DZD refused: {error}", messages.ERROR)
        except SatimError as error:
            text = f"Refund of {amount} DZD: {error}. Check the payment before you try again."
            self._note(request, payment, text, messages.WARNING)
        else:
            self._note(request, payment, f"Refunded {amount} DZD", messages.SUCCESS)

    def _settle(self, request: HttpRequest, payment: Payment, *, is_done: bool) -> None:
        refund = payment.refunds.filter(state=Refund.State.SENT).first()
        if refund is None:
            return
        answer = "done" if is_done else "not done"
        refund.settle(done=is_done, note=f"Marked as {answer} by {request.user}")
        text = f"Refund of {refund.amount} DZD marked as {answer}"
        self._note(request, payment, text, messages.SUCCESS)

    def _note(self, request: HttpRequest, payment: Payment, text: str, level: int) -> None:
        """Tell the user, and keep it in the history of the payment."""
        self.message_user(request, text, level)
        self.log_change(request, payment, text)
