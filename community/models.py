from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models import Q


class Building(models.Model):
    name = models.CharField(max_length=100, unique=True)
    invite_code = models.CharField(max_length=32, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class Resident(AbstractUser):
    username = models.CharField(max_length=150, unique=True)
    display_name = models.CharField(max_length=80)
    flat_number = models.CharField(max_length=12)
    building = models.ForeignKey(Building, on_delete=models.PROTECT, related_name="residents")

    class Meta:
        constraints = [models.UniqueConstraint(fields=("building", "flat_number"), name="unique_flat_per_building")]

    def __str__(self):
        return f"{self.display_name} · {self.flat_number}"


class Block(models.Model):
    blocker = models.ForeignKey(Resident, on_delete=models.CASCADE, related_name="blocks_sent")
    blocked = models.ForeignKey(Resident, on_delete=models.CASCADE, related_name="blocks_received")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=("blocker", "blocked"), name="unique_resident_block")]


class Item(models.Model):
    owner = models.ForeignKey(Resident, on_delete=models.CASCADE, related_name="items")
    name = models.CharField(max_length=80)
    description = models.CharField(max_length=180, blank=True)
    category = models.CharField(max_length=30, default="Home")
    is_available = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("name", "id")

    def __str__(self):
        return self.name


class LoanRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Waiting for a neighbour"
        ACCEPTED = "accepted", "Accepted"
        HANDED_OVER = "handed_over", "Handed over"
        RETURNED = "returned", "Returned"
        DECLINED = "declined", "Declined"
        EXPIRED = "expired", "Expired"

    item = models.ForeignKey(Item, on_delete=models.CASCADE, related_name="requests")
    borrower = models.ForeignKey(Resident, on_delete=models.CASCADE, related_name="borrow_requests")
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    accepted_at = models.DateTimeField(null=True, blank=True)
    handed_over_at = models.DateTimeField(null=True, blank=True)
    returned_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ("-created_at",)
        constraints = [
            models.UniqueConstraint(
                fields=("item", "borrower"),
                condition=Q(status="pending"),
                name="one_pending_request_per_borrower_item",
            ),
            models.UniqueConstraint(
                fields=("item",),
                condition=Q(status__in=("accepted", "handed_over")),
                name="one_active_loan_per_item",
            ),
        ]

    @property
    def lender(self):
        return self.item.owner


class Report(models.Model):
    class Reason(models.TextChoices):
        SAFETY = "safety", "Safety concern"
        CONDUCT = "conduct", "Neighbour conduct"
        LISTING = "listing", "Misleading item listing"
        OTHER = "other", "Something else"

    reporter = models.ForeignKey(Resident, on_delete=models.CASCADE, related_name="reports_sent")
    reported = models.ForeignKey(Resident, on_delete=models.CASCADE, related_name="reports_received")
    loan = models.ForeignKey(LoanRequest, null=True, blank=True, on_delete=models.SET_NULL, related_name="reports")
    reason = models.CharField(max_length=16, choices=Reason.choices)
    details = models.CharField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class PushSubscription(models.Model):
    resident = models.ForeignKey(Resident, on_delete=models.CASCADE, related_name="push_subscriptions")
    endpoint = models.URLField(max_length=2000, unique=True)
    p256dh = models.CharField(max_length=255)
    auth = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
