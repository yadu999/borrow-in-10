from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from datetime import timedelta
from unittest.mock import patch

from .models import Block, Building, Item, LoanRequest, PushSubscription, Report, Resident


@override_settings(BUILDING_INVITE_CODE="TEST10", SECURE_SSL_REDIRECT=False)
class JoinTests(TestCase):
    def test_join_creates_resident_and_building(self):
        response = self.client.post(reverse("join"), {
            "invite_code": "TEST10", "display_name": "Asha Rao", "flat_number": "2a",
        })
        self.assertRedirects(response, reverse("home"))
        resident = Resident.objects.get()
        self.assertEqual(resident.display_name, "Asha Rao")
        self.assertEqual(resident.flat_number, "2A")
        self.assertTrue(self.client.session.get("_auth_user_id"))

    def test_shared_join_link_prefills_the_building_code(self):
        response = self.client.get(reverse("join"), {"code": "TEST10"})
        self.assertEqual(response.context["form"]["invite_code"].value(), "TEST10")

    def test_wrong_invite_code_does_not_create_resident(self):
        response = self.client.post(reverse("join"), {
            "invite_code": "NOPE", "display_name": "Asha", "flat_number": "2A",
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "That invite code doesn’t match this building")
        self.assertEqual(Resident.objects.count(), 0)

    def test_existing_flat_cannot_be_claimed_again(self):
        building = Building.objects.create(name="The Green House", invite_code="TEST10")
        Resident.objects.create_user(
            username=f"{building.pk}-2a", password="unused", display_name="Asha", flat_number="2A", building=building,
        )
        response = self.client.post(reverse("join"), {
            "invite_code": "TEST10", "display_name": "Someone else", "flat_number": "2A",
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "That flat has already joined")
        self.assertEqual(Resident.objects.get().display_name, "Asha")

    def test_join_requires_csrf(self):
        client = self.client_class(enforce_csrf_checks=True)
        response = client.post(reverse("join"), {
            "invite_code": "TEST10", "display_name": "Asha", "flat_number": "2A",
        })
        self.assertEqual(response.status_code, 403)


@override_settings(SECURE_SSL_REDIRECT=False)
class ShelfTests(TestCase):
    def setUp(self):
        self.building = Building.objects.create(name="The Green House", invite_code="GREENHOUSE10")
        self.other_building = Building.objects.create(name="Other House", invite_code="OTHER10")
        self.asha = Resident.objects.create_user(username="asha", password="pass", display_name="Asha", flat_number="2A", building=self.building)
        self.kabir = Resident.objects.create_user(username="kabir", password="pass", display_name="Kabir", flat_number="2B", building=self.building)
        self.other = Resident.objects.create_user(username="elsewhere", password="pass", display_name="Elsewhere", flat_number="1A", building=self.other_building)

    def test_add_item_appears_for_neighbours_in_same_building(self):
        self.client.force_login(self.asha)
        response = self.client.post("/shelf/add/", {"name": "Hand drill", "category": "Tools", "description": "Cordless"})
        self.assertRedirects(response, reverse("shelf_page"))
        item = Item.objects.get(owner=self.asha)
        self.client.force_login(self.kabir)
        response = self.client.get("/")
        self.assertContains(response, "Hand drill")
        self.assertNotContains(response, item.owner.flat_number)

    def test_items_from_another_building_are_hidden(self):
        Item.objects.create(owner=self.other, name="Outside saw", category="Tools")
        self.client.force_login(self.asha)
        self.assertNotContains(self.client.get("/"), "Outside saw")

    def test_resident_can_toggle_only_their_own_item(self):
        item = Item.objects.create(owner=self.asha, name="Kettle")
        self.client.force_login(self.kabir)
        response = self.client.post(f"/shelf/{item.pk}/toggle/")
        self.assertEqual(response.status_code, 404)
        item.refresh_from_db()
        self.assertTrue(item.is_available)
        self.client.force_login(self.asha)
        self.client.post(f"/shelf/{item.pk}/toggle/")
        item.refresh_from_db()
        self.assertFalse(item.is_available)

    def test_search_and_category_filters_only_show_matching_building_items(self):
        Item.objects.create(owner=self.kabir, name="Hand drill", category="Tools", description="Cordless")
        Item.objects.create(owner=self.kabir, name="Tea kettle", category="Kitchen")
        Item.objects.create(owner=self.other, name="Hand drill", category="Tools")
        self.client.force_login(self.asha)
        response = self.client.get("/", {"q": "drill", "category": "Tools"})
        self.assertContains(response, "Hand drill")
        self.assertNotContains(response, "Tea kettle")
        self.assertNotContains(response, "Outside saw")
        self.assertEqual(response.context["borrowed_from_neighbours"].count(), 1)
        self.assertEqual(response.context["available_item_count"], 2)
        self.assertEqual(response.context["sharing_neighbour_count"], 1)
        self.assertEqual(response.context["filtered_sharing_neighbour_count"], 1)
        self.assertContains(response, "data-share-building")

    def test_htmx_search_returns_only_the_results_fragment(self):
        Item.objects.create(owner=self.kabir, name="Hand drill", category="Tools")
        self.client.force_login(self.asha)
        response = self.client.get("/", {"q": "drill"}, HTTP_HX_REQUEST="true", HTTP_HX_TARGET="browse-results")
        self.assertContains(response, "Hand drill")
        self.assertNotContains(response, "What do you need?")

    def test_resident_features_have_separate_pages_and_active_navigation(self):
        Item.objects.create(owner=self.asha, name="My ladder", category="Tools")
        Item.objects.create(owner=self.kabir, name="Neighbour kettle", category="Kitchen")
        self.client.force_login(self.asha)

        find_response = self.client.get(reverse("home"))
        self.assertContains(find_response, "Find a thing")
        self.assertContains(find_response, 'aria-current="page">')
        self.assertNotContains(find_response, "My ladder")
        self.assertNotContains(find_response, "Add to my shelf")

        shelf_response = self.client.get(reverse("shelf_page"))
        self.assertContains(shelf_response, "My ladder")
        self.assertContains(shelf_response, "Add to my shelf")
        self.assertNotContains(shelf_response, "Neighbour kettle")

        requests_response = self.client.get(reverse("requests_page"))
        self.assertContains(requests_response, "From your neighbours")
        self.assertNotContains(requests_response, "Find a thing")
        self.assertNotContains(requests_response, "Add to my shelf")

    def test_separate_resident_pages_require_sign_in(self):
        self.assertRedirects(self.client.get(reverse("requests_page")), reverse("join"))
        self.assertRedirects(self.client.get(reverse("shelf_page")), reverse("join"))

    def test_invalid_item_form_keeps_requests_and_push_context(self):
        self.client.force_login(self.asha)
        response = self.client.post("/shelf/add/", {"name": "", "category": "Tools", "description": ""})
        self.assertEqual(response.status_code, 200)
        self.assertIn("inbox", response.context)
        self.assertIn("outbox", response.context)
        self.assertIn("vapid_public_key", response.context)

    def test_sign_out_ends_session(self):
        self.client.force_login(self.asha)
        response = self.client.post("/sign-out/")
        self.assertRedirects(response, "/join/")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_resident_can_edit_their_listing(self):
        item = Item.objects.create(owner=self.asha, name="Kettle", category="Home")
        self.client.force_login(self.asha)
        response = self.client.post(f"/shelf/{item.pk}/edit/", {"name": "Electric kettle", "category": "Kitchen", "description": "One litre"})
        self.assertRedirects(response, reverse("shelf_page"))
        item.refresh_from_db()
        self.assertEqual((item.name, item.category, item.description), ("Electric kettle", "Kitchen", "One litre"))

    def test_resident_cannot_edit_another_residents_listing(self):
        item = Item.objects.create(owner=self.kabir, name="Kettle", category="Home")
        self.client.force_login(self.asha)
        self.assertEqual(self.client.post(f"/shelf/{item.pk}/edit/", {"name": "Changed"}).status_code, 404)
        item.refresh_from_db()
        self.assertEqual(item.name, "Kettle")

    def test_item_category_must_be_one_of_the_supported_categories(self):
        self.client.force_login(self.asha)
        response = self.client.post("/shelf/add/", {"name": "Mystery item", "category": "Invented", "description": ""})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Item.objects.filter(name="Mystery item").exists())
        self.assertContains(response, "Select a valid choice")


@override_settings(SECURE_SSL_REDIRECT=False)
class RequestTests(TestCase):
    def setUp(self):
        self.building = Building.objects.create(name="The Green House", invite_code="GREENHOUSE10")
        self.lender = Resident.objects.create_user(username="asha", password="pass", display_name="Asha", flat_number="2A", building=self.building)
        self.borrower = Resident.objects.create_user(username="kabir", password="pass", display_name="Kabir", flat_number="2B", building=self.building)
        self.other_borrower = Resident.objects.create_user(username="mina", password="pass", display_name="Mina", flat_number="3A", building=self.building)
        self.item = Item.objects.create(owner=self.lender, name="Hand drill", category="Tools")

    def test_request_only_appears_for_item_lender(self):
        self.client.force_login(self.borrower)
        self.client.post(f"/items/{self.item.pk}/request/")
        self.client.force_login(self.lender)
        self.assertContains(self.client.get("/requests/"), "Kabir")
        self.client.force_login(self.other_borrower)
        self.assertNotContains(self.client.get("/requests/"), "Kabir")

    def test_duplicate_request_does_not_create_another_pending_loan(self):
        self.client.force_login(self.borrower)
        self.client.post(f"/items/{self.item.pk}/request/")
        self.client.post(f"/items/{self.item.pk}/request/")
        self.assertEqual(LoanRequest.objects.filter(item=self.item, borrower=self.borrower, status=LoanRequest.Status.PENDING).count(), 1)

    def test_request_count_excludes_completed_history(self):
        for index in range(6):
            LoanRequest.objects.create(item=self.item, borrower=self.borrower, status=LoanRequest.Status.DECLINED, expires_at=timezone.now() - timedelta(minutes=index + 1))
        self.client.force_login(self.borrower)
        response = self.client.get("/requests/")
        self.assertEqual(response.context["request_count"], 0)
        self.assertEqual(len(response.context["outbox"]), 5)

    def test_accept_matches_and_reveals_flat_numbers(self):
        loan = LoanRequest.objects.create(item=self.item, borrower=self.borrower, expires_at=timezone.now() + timedelta(minutes=10))
        self.client.force_login(self.lender)
        self.client.post(f"/requests/{loan.pk}/accept/")
        loan.refresh_from_db()
        self.assertEqual(loan.status, LoanRequest.Status.ACCEPTED)
        self.client.force_login(self.borrower)
        response = self.client.get("/requests/")
        self.assertContains(response, "Flat 2A")
        self.assertContains(response, "Flat 2B")

    def test_first_accept_closes_other_requests_for_same_item(self):
        first = LoanRequest.objects.create(item=self.item, borrower=self.borrower, expires_at=timezone.now() + timedelta(minutes=10))
        second = LoanRequest.objects.create(item=self.item, borrower=self.other_borrower, expires_at=timezone.now() + timedelta(minutes=10))
        self.client.force_login(self.lender)
        self.client.post(f"/requests/{first.pk}/accept/")
        self.client.post(f"/requests/{second.pk}/accept/")
        first.refresh_from_db()
        second.refresh_from_db()
        self.assertEqual(first.status, LoanRequest.Status.ACCEPTED)
        self.assertEqual(second.status, LoanRequest.Status.DECLINED)

    def test_expired_request_offers_retry(self):
        loan = LoanRequest.objects.create(item=self.item, borrower=self.borrower, expires_at=timezone.now() - timedelta(seconds=1))
        self.client.force_login(self.borrower)
        response = self.client.get("/requests/")
        loan.refresh_from_db()
        self.assertEqual(loan.status, LoanRequest.Status.EXPIRED)
        self.assertContains(response, "Try again")

    def test_item_with_active_loan_is_not_offered_or_requestable(self):
        LoanRequest.objects.create(item=self.item, borrower=self.borrower, status=LoanRequest.Status.ACCEPTED, expires_at=timezone.now() + timedelta(minutes=10), accepted_at=timezone.now())
        self.client.force_login(self.other_borrower)
        response = self.client.get("/")
        self.assertNotIn(self.item, response.context["borrowed_from_neighbours"])
        self.assertEqual(self.client.post(f"/items/{self.item.pk}/request/").status_code, 404)

    def test_cross_building_request_is_hidden_and_cannot_be_accepted(self):
        other_building = Building.objects.create(name="Other House", invite_code="OTHER10")
        outside = Resident.objects.create_user(username="outside", password="pass", display_name="Outside", flat_number="1A", building=other_building)
        loan = LoanRequest.objects.create(item=self.item, borrower=outside, expires_at=timezone.now() + timedelta(minutes=10))
        self.client.force_login(self.lender)
        self.assertNotContains(self.client.get("/"), "Outside")
        self.assertEqual(self.client.post(f"/requests/{loan.pk}/accept/").status_code, 404)
        self.assertEqual(self.client.get(f"/requests/{loan.pk}/status/").status_code, 404)


@override_settings(SECURE_SSL_REDIRECT=False)
class HandoverSafetyTests(TestCase):
    def setUp(self):
        self.building = Building.objects.create(name="The Green House", invite_code="GREENHOUSE10")
        self.lender = Resident.objects.create_user(username="asha", password="pass", display_name="Asha", flat_number="2A", building=self.building)
        self.borrower = Resident.objects.create_user(username="kabir", password="pass", display_name="Kabir", flat_number="2B", building=self.building)
        self.item = Item.objects.create(owner=self.lender, name="Hand drill")
        self.loan = LoanRequest.objects.create(item=self.item, borrower=self.borrower, status=LoanRequest.Status.ACCEPTED, expires_at=timezone.now() + timedelta(minutes=10), accepted_at=timezone.now())

    def test_borrower_marks_handover_then_lender_confirms_return(self):
        self.client.force_login(self.borrower)
        response = self.client.post(f"/requests/{self.loan.pk}/handover/")
        self.assertRedirects(response, reverse("requests_page"))
        self.loan.refresh_from_db()
        self.assertEqual(self.loan.status, LoanRequest.Status.HANDED_OVER)
        self.client.force_login(self.lender)
        self.client.post(f"/requests/{self.loan.pk}/return/")
        self.loan.refresh_from_db()
        self.assertEqual(self.loan.status, LoanRequest.Status.RETURNED)
        self.assertIsNotNone(self.loan.returned_at)

    def test_only_matched_neighbour_can_block_or_report(self):
        self.client.force_login(self.borrower)
        response = self.client.post(f"/residents/{self.lender.pk}/block/")
        self.assertRedirects(response, reverse("requests_page"))
        self.assertTrue(Block.objects.filter(blocker=self.borrower, blocked=self.lender).exists())
        self.client.post(f"/requests/{self.loan.pk}/report/", {"reason": "safety", "details": "Unsafe handoff"})
        report = Report.objects.get()
        self.assertEqual(report.reporter, self.borrower)
        self.assertEqual(report.reported, self.lender)

    def test_cannot_block_resident_in_another_building(self):
        other_building = Building.objects.create(name="Other House", invite_code="OTHER10")
        other = Resident.objects.create_user(username="outside", password="pass", display_name="Outside", flat_number="1A", building=other_building)
        self.client.force_login(self.borrower)
        self.assertEqual(self.client.post(f"/residents/{other.pk}/block/").status_code, 404)


@override_settings(SECURE_SSL_REDIRECT=False)
class PushTests(TestCase):
    def setUp(self):
        building = Building.objects.create(name="The Green House", invite_code="GREENHOUSE10")
        self.resident = Resident.objects.create_user(username="asha", password="pass", display_name="Asha", flat_number="2A", building=building)

    def test_resident_can_register_and_remove_own_subscription(self):
        self.client.force_login(self.resident)
        data = {"endpoint": "https://push.example.test/sub/abc", "keys": {"p256dh": "key-a", "auth": "key-b"}}
        response = self.client.post("/push/subscribe/", data, content_type="application/json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(PushSubscription.objects.get().resident, self.resident)
        response = self.client.post("/push/unsubscribe/", {"endpoint": data["endpoint"]}, content_type="application/json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(PushSubscription.objects.count(), 0)

    def test_bad_subscription_is_rejected(self):
        self.client.force_login(self.resident)
        response = self.client.post("/push/subscribe/", {"endpoint": "http://not-secure", "keys": {}}, content_type="application/json")
        self.assertEqual(response.status_code, 400)

    def test_service_worker_is_available_without_static_root(self):
        response = self.client.get("/service-worker.js")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/javascript")
        body = b"".join(response.streaming_content)
        self.assertIn(b"addEventListener(\"push\"", body)
        self.assertIn(b"addEventListener(\"fetch\"", body)
        self.assertIn(b"/static/offline.html", body)

    @patch("community.views.webpush")
    @override_settings(VAPID_PUBLIC_KEY="public-key", VAPID_PRIVATE_KEY="private-key", VAPID_CLAIMS_EMAIL="mailto:test@example.test")
    def test_new_request_sends_push_to_lender_subscription(self, mocked_webpush):
        borrower = Resident.objects.create_user(username="kabir", password="pass", display_name="Kabir", flat_number="2B", building=self.resident.building)
        item = Item.objects.create(owner=self.resident, name="Hand drill")
        PushSubscription.objects.create(resident=self.resident, endpoint="https://push.example.test/sub/one", p256dh="public", auth="auth")
        self.client.force_login(borrower)
        self.client.post(f"/items/{item.pk}/request/")
        mocked_webpush.assert_called_once()
        self.assertEqual(mocked_webpush.call_args.kwargs["subscription_info"]["endpoint"], "https://push.example.test/sub/one")


class SeedCommandTests(TestCase):
    @override_settings(BUILDING_INVITE_CODE="SEED10")
    def test_seed_is_repeatable_and_creates_fake_neighbours_with_items(self):
        from django.core.management import call_command
        call_command("seed_demo", verbosity=0)
        call_command("seed_demo", verbosity=0)
        self.assertEqual(Resident.objects.filter(building__invite_code="SEED10").count(), 4)
        self.assertGreaterEqual(Item.objects.filter(owner__building__invite_code="SEED10").count(), 5)
