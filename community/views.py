from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, logout
from django.core.exceptions import ValidationError
import json
from datetime import timedelta
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.contrib.staticfiles import finders
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import CATEGORY_CHOICES, ItemForm, JoinForm, ReportForm
from .models import Block, Building, Item, LoanRequest, PushSubscription
from django_ratelimit.decorators import ratelimit
from pywebpush import WebPushException, webpush


def home(request):
    if request.user.is_authenticated:
        context = _home_context(request.user, search=request.GET.get("q", "").strip()[:80], category=request.GET.get("category", "").strip())
        if request.headers.get("HX-Request") == "true" and request.headers.get("HX-Target") == "browse-results":
            return render(request, "community/browse_results.html", context)
        context["current_page"] = "find"
        return render(request, "community/find.html", context)
    return redirect("join")


def requests_page(request):
    if not request.user.is_authenticated:
        return redirect("join")
    context = _home_context(request.user)
    context["current_page"] = "requests"
    return render(request, "community/requests.html", context)


def shelf_page(request):
    if not request.user.is_authenticated:
        return redirect("join")
    context = _home_context(request.user)
    context["current_page"] = "shelf"
    return render(request, "community/shelf.html", context)


def _home_context(resident, item_form=None, search="", category=""):
    LoanRequest.objects.filter(
        status=LoanRequest.Status.PENDING,
        expires_at__lte=timezone.now(),
        item__owner__building=resident.building,
    ).update(status=LoanRequest.Status.EXPIRED)
    available_items = Item.objects.filter(
        owner__building=resident.building,
        is_available=True,
    ).exclude(requests__status__in=(LoanRequest.Status.ACCEPTED, LoanRequest.Status.HANDED_OVER)).exclude(owner=resident).exclude(owner__blocks_sent__blocked=resident).exclude(owner__blocks_received__blocker=resident).select_related("owner")
    available_item_count = available_items.count()
    sharing_neighbour_count = available_items.values("owner_id").distinct().count()
    borrowed_from_neighbours = available_items
    if search:
        borrowed_from_neighbours = borrowed_from_neighbours.filter(Q(name__icontains=search) | Q(description__icontains=search) | Q(owner__display_name__icontains=search))
    categories = tuple(label for value, label in CATEGORY_CHOICES if value)
    if category in categories:
        borrowed_from_neighbours = borrowed_from_neighbours.filter(category=category)
    else:
        category = ""
    filtered_sharing_neighbour_count = borrowed_from_neighbours.values("owner_id").distinct().count()
    my_items = Item.objects.filter(owner=resident)
    inbox = LoanRequest.objects.filter(
        item__owner=resident,
        item__owner__building=resident.building,
        borrower__building=resident.building,
    ).exclude(borrower__blocks_sent__blocked=resident).exclude(borrower__blocks_received__blocker=resident).filter(
        Q(status=LoanRequest.Status.PENDING) | Q(status__in=(LoanRequest.Status.ACCEPTED, LoanRequest.Status.HANDED_OVER))
    ).select_related("item", "borrower")
    outbox_query = LoanRequest.objects.filter(
        borrower=resident,
        item__owner__building=resident.building,
    ).exclude(item__owner__blocks_sent__blocked=resident).exclude(item__owner__blocks_received__blocker=resident).filter(
        status__in=(LoanRequest.Status.PENDING, LoanRequest.Status.ACCEPTED, LoanRequest.Status.HANDED_OVER, LoanRequest.Status.EXPIRED, LoanRequest.Status.DECLINED, LoanRequest.Status.RETURNED)
    ).select_related("item", "item__owner")
    active_outbox_count = outbox_query.filter(status__in=(LoanRequest.Status.PENDING, LoanRequest.Status.ACCEPTED, LoanRequest.Status.HANDED_OVER)).count()
    # Keep recent history useful without letting declined/returned requests
    # grow the Requests page forever. The badge still counts all active asks.
    outbox = outbox_query[:5]
    return {
        "building": resident.building,
        "borrowed_from_neighbours": borrowed_from_neighbours,
        "my_items": my_items,
        "item_form": item_form or ItemForm(),
        "inbox": inbox,
        "outbox": outbox,
        "request_count": inbox.count() + active_outbox_count,
        "vapid_public_key": settings.VAPID_PUBLIC_KEY,
        "search": search,
        "selected_category": category,
        "categories": categories,
        "category_choices": CATEGORY_CHOICES,
        "available_item_count": available_item_count,
        "sharing_neighbour_count": sharing_neighbour_count,
        "filtered_sharing_neighbour_count": filtered_sharing_neighbour_count,
        "building_invite_code": settings.BUILDING_INVITE_CODE,
    }


@require_POST
def sign_out(request):
    logout(request)
    messages.success(request, "You are signed out.")
    return redirect("join")


@ratelimit(key="ip", rate="10/h", method="POST", block=True)
def join(request):
    if request.user.is_authenticated:
        return redirect("home")
    form = JoinForm(request.POST or None, initial={"invite_code": request.GET.get("code", "")})
    if request.method == "POST" and form.is_valid():
        building, _ = Building.objects.get_or_create(
            invite_code=settings.BUILDING_INVITE_CODE,
            defaults={"name": "The Green House", "invite_code": settings.BUILDING_INVITE_CODE},
        )
        try:
            resident = form.save(building)
        except ValidationError as error:
            form.add_error(None, error)
            return render(request, "community/join.html", {"form": form})
        resident.backend = "django.contrib.auth.backends.ModelBackend"
        login(request, resident)
        messages.success(request, f"You’re in, {resident.display_name}.")
        return redirect("home")
    return render(request, "community/join.html", {"form": form})


@ratelimit(key="user", rate="20/h", method="POST", block=True)
@require_POST
def add_item(request):
    if not request.user.is_authenticated:
        return redirect("join")
    form = ItemForm(request.POST)
    if form.is_valid():
        item = form.save(commit=False)
        item.owner = request.user
        item.save()
        messages.success(request, f"{item.name} is on your shelf.")
        return redirect("shelf_page")
    context = _home_context(request.user, item_form=form)
    context["current_page"] = "shelf"
    return render(request, "community/shelf.html", context)


@ratelimit(key="user", rate="20/h", method="POST", block=True)
@require_POST
def edit_item(request, item_id):
    if not request.user.is_authenticated:
        return redirect("join")
    item = get_object_or_404(Item, pk=item_id, owner=request.user)
    form = ItemForm(request.POST, instance=item)
    if form.is_valid():
        form.save()
        messages.success(request, f"{item.name} was updated.")
        return redirect("shelf_page")
    context = _home_context(request.user)
    context.update({"editing_item_id": item.pk, "edit_item_form": form})
    context["current_page"] = "shelf"
    return render(request, "community/shelf.html", context)


@require_POST
def toggle_item(request, item_id):
    if not request.user.is_authenticated:
        return redirect("join")
    item = get_object_or_404(Item, pk=item_id, owner=request.user)
    item.is_available = not item.is_available
    item.save(update_fields=("is_available",))
    return redirect("shelf_page")


@ratelimit(key="user", rate="30/h", method="POST", block=True)
@require_POST
def create_request(request, item_id):
    if not request.user.is_authenticated:
        return redirect("join")
    now = timezone.now()
    with transaction.atomic():
        item = get_object_or_404(
            Item.objects.select_for_update(of=("self",)),
            pk=item_id,
            owner__building=request.user.building,
            is_available=True,
        )
        if item.requests.filter(status__in=(LoanRequest.Status.ACCEPTED, LoanRequest.Status.HANDED_OVER)).exists():
            raise Http404
        if item.owner_id == request.user.id or item.owner.blocks_sent.filter(blocked=request.user).exists() or item.owner.blocks_received.filter(blocker=request.user).exists():
            return render(request, "community/error.html", {"message": "That item can’t be requested from this account."}, status=403)
        LoanRequest.objects.filter(item=item, borrower=request.user, status=LoanRequest.Status.PENDING, expires_at__lte=now).update(status=LoanRequest.Status.EXPIRED)
        already_requested = LoanRequest.objects.filter(item=item, borrower=request.user, status=LoanRequest.Status.PENDING, expires_at__gt=now).exists()
        loan = None
        if not already_requested:
            loan = LoanRequest.objects.create(item=item, borrower=request.user, expires_at=now + timedelta(minutes=10))
    if already_requested:
        messages.info(request, "You already have a request waiting for this item.")
        return redirect("requests_page")
    notify_lender(loan)
    messages.success(request, f"Request sent for {item.name}. Your neighbour has ten minutes to reply.")
    return redirect("requests_page")


@require_POST
def accept_request(request, request_id):
    if not request.user.is_authenticated:
        return redirect("join")
    now = timezone.now()
    try:
        with transaction.atomic():
            item_id = LoanRequest.objects.filter(pk=request_id, item__owner=request.user, borrower__building=request.user.building).values_list("item_id", flat=True).first()
            if item_id is None:
                get_object_or_404(LoanRequest, pk=request_id, item__owner=request.user, borrower__building=request.user.building)
            # Lock in a consistent order: item first, then request. Competing accepts
            # for one item serialize here on PostgreSQL before touching sibling rows.
            Item.objects.select_for_update(of=("self",)).get(pk=item_id, owner=request.user)
            loan = get_object_or_404(LoanRequest.objects.select_for_update(of=("self",)), pk=request_id, item__owner=request.user, borrower__building=request.user.building)
            if loan.status != LoanRequest.Status.PENDING or loan.expires_at <= now:
                if loan.status == LoanRequest.Status.PENDING:
                    loan.status = LoanRequest.Status.EXPIRED
                    loan.save(update_fields=("status",))
                messages.error(request, "This request has expired or was already answered.")
                return redirect("requests_page")
            LoanRequest.objects.filter(item_id=loan.item_id, status=LoanRequest.Status.PENDING, expires_at__gt=now).exclude(pk=loan.pk).update(status=LoanRequest.Status.DECLINED)
            loan.status = LoanRequest.Status.ACCEPTED
            loan.accepted_at = now
            loan.save(update_fields=("status", "accepted_at"))
    except IntegrityError:
        messages.error(request, "Someone else accepted a request for this item first.")
        return redirect("requests_page")
    messages.success(request, f"You matched with {loan.borrower.display_name}. You can now see each other’s flat numbers.")
    return redirect("requests_page")


@require_POST
def decline_request(request, request_id):
    if not request.user.is_authenticated:
        return redirect("join")
    with transaction.atomic():
        item_id = LoanRequest.objects.filter(pk=request_id, item__owner=request.user, borrower__building=request.user.building).values_list("item_id", flat=True).first()
        if item_id is None:
            get_object_or_404(LoanRequest, pk=request_id, item__owner=request.user, borrower__building=request.user.building)
        Item.objects.select_for_update(of=("self",)).get(pk=item_id, owner=request.user)
        loan = get_object_or_404(LoanRequest.objects.select_for_update(of=("self",)), pk=request_id, item__owner=request.user, borrower__building=request.user.building, status=LoanRequest.Status.PENDING)
        loan.status = LoanRequest.Status.DECLINED
        loan.save(update_fields=("status",))
    return redirect("requests_page")


def request_status(request, request_id):
    if not request.user.is_authenticated:
        return redirect("join")
    loan = get_object_or_404(LoanRequest.objects.select_related("item", "item__owner", "borrower"), pk=request_id, item__owner__building=request.user.building, borrower__building=request.user.building)
    if request.user.id not in (loan.borrower_id, loan.item.owner_id):
        return render(request, "community/error.html", {"message": "This request isn’t available to your account."}, status=404)
    if loan.status == LoanRequest.Status.PENDING and loan.expires_at <= timezone.now():
        LoanRequest.objects.filter(pk=loan.pk, status=LoanRequest.Status.PENDING).update(status=LoanRequest.Status.EXPIRED)
        loan.status = LoanRequest.Status.EXPIRED
    return render(request, "community/request_status.html", {"loan": loan, "now": timezone.now()})


@require_POST
def confirm_handover(request, request_id):
    if not request.user.is_authenticated:
        return redirect("join")
    loan = get_object_or_404(LoanRequest, pk=request_id, borrower=request.user, item__owner__building=request.user.building, status=LoanRequest.Status.ACCEPTED)
    loan.status = LoanRequest.Status.HANDED_OVER
    loan.handed_over_at = timezone.now()
    loan.save(update_fields=("status", "handed_over_at"))
    messages.success(request, "Handover marked. Your neighbour can confirm the return when it’s back.")
    return redirect("requests_page")


@require_POST
def confirm_return(request, request_id):
    if not request.user.is_authenticated:
        return redirect("join")
    loan = get_object_or_404(LoanRequest, pk=request_id, item__owner=request.user, borrower__building=request.user.building, status=LoanRequest.Status.HANDED_OVER)
    loan.status = LoanRequest.Status.RETURNED
    loan.returned_at = timezone.now()
    loan.save(update_fields=("status", "returned_at"))
    messages.success(request, "Return confirmed. Thanks for sharing!")
    return redirect("requests_page")


@require_POST
def block_resident(request, resident_id):
    if not request.user.is_authenticated:
        return redirect("join")
    target = get_object_or_404(request.user.building.residents, pk=resident_id)
    if target.pk == request.user.pk:
        return render(request, "community/error.html", {"message": "You can’t block your own account."}, status=400)
    Block.objects.get_or_create(blocker=request.user, blocked=target)
    messages.success(request, "That neighbour is blocked. Their items and requests are hidden from you.")
    return redirect("requests_page")


@require_POST
@ratelimit(key="user", rate="5/h", method="POST", block=True)
def report_resident(request, request_id):
    if not request.user.is_authenticated:
        return redirect("join")
    loan = get_object_or_404(LoanRequest.objects.select_related("item", "borrower"), pk=request_id, item__owner__building=request.user.building, borrower__building=request.user.building)
    if request.user.id == loan.borrower_id:
        target = loan.item.owner
    elif request.user.id == loan.item.owner_id:
        target = loan.borrower
    else:
        return render(request, "community/error.html", {"message": "This request isn’t available to your account."}, status=404)
    if target.building_id != request.user.building_id:
        return render(request, "community/error.html", {"message": "That neighbour isn’t in your building."}, status=404)
    form = ReportForm(request.POST)
    if form.is_valid():
        report = form.save(commit=False)
        report.reporter = request.user
        report.reported = target
        report.loan = loan
        report.save()
        messages.success(request, "Your report was sent to the building team.")
    else:
        messages.error(request, "Choose a report reason and try again.")
    return redirect("requests_page")


@ratelimit(key="user", rate="20/h", method="POST", block=True)
def subscribe_push(request):
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Sign in first."}, status=401)
    if request.method != "POST":
        return JsonResponse({"error": "POST required."}, status=405)
    try:
        data = json.loads(request.body)
        endpoint = data["endpoint"]
        keys = data["keys"]
        p256dh, auth = keys["p256dh"], keys["auth"]
        if not endpoint.startswith("https://") or not p256dh or not auth:
            raise ValueError
    except (KeyError, TypeError, ValueError, json.JSONDecodeError):
        return JsonResponse({"error": "Invalid push subscription."}, status=400)
    PushSubscription.objects.update_or_create(endpoint=endpoint, defaults={"resident": request.user, "p256dh": p256dh, "auth": auth})
    return JsonResponse({"ok": True})


@ratelimit(key="user", rate="20/h", method="POST", block=True)
@require_POST
def unsubscribe_push(request):
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Sign in first."}, status=401)
    try:
        endpoint = json.loads(request.body)["endpoint"]
    except (KeyError, TypeError, json.JSONDecodeError):
        return JsonResponse({"error": "Invalid push subscription."}, status=400)
    PushSubscription.objects.filter(resident=request.user, endpoint=endpoint).delete()
    return JsonResponse({"ok": True})


def notify_lender(loan):
    if not settings.VAPID_PRIVATE_KEY or not settings.VAPID_PUBLIC_KEY:
        return
    payload = json.dumps({
        "title": "A neighbour needs something",
        "body": f"{loan.borrower.display_name} requested {loan.item.name}.",
        "url": "/#inbox-section",
    })
    for subscription in loan.item.owner.push_subscriptions.all():
        try:
            webpush(
                subscription_info={
                    "endpoint": subscription.endpoint,
                    "keys": {"p256dh": subscription.p256dh, "auth": subscription.auth},
                },
                data=payload,
                vapid_private_key=settings.VAPID_PRIVATE_KEY,
                vapid_claims={"sub": settings.VAPID_CLAIMS_EMAIL},
            )
        except WebPushException as error:
            if getattr(getattr(error, "response", None), "status_code", None) in (404, 410):
                subscription.delete()


def service_worker(request):
    worker_path = finders.find("sw.js")
    if not worker_path:
        raise Http404
    return FileResponse(open(worker_path, "rb"), content_type="application/javascript")


def permission_denied(request, exception=None):
    return render(request, "community/error.html", {"message": "Too many tries for now. Please wait a little and try again."}, status=403)
