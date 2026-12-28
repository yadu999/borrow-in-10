from django.urls import path
from . import views

urlpatterns = [
    path("service-worker.js", views.service_worker, name="service_worker"),
    path("", views.home, name="home"),
    path("requests/", views.requests_page, name="requests_page"),
    path("shelf/", views.shelf_page, name="shelf_page"),
    path("join/", views.join, name="join"),
    path("sign-out/", views.sign_out, name="sign_out"),
    path("shelf/add/", views.add_item, name="add_item"),
    path("shelf/<int:item_id>/edit/", views.edit_item, name="edit_item"),
    path("shelf/<int:item_id>/toggle/", views.toggle_item, name="toggle_item"),
    path("items/<int:item_id>/request/", views.create_request, name="create_request"),
    path("requests/<int:request_id>/accept/", views.accept_request, name="accept_request"),
    path("requests/<int:request_id>/decline/", views.decline_request, name="decline_request"),
    path("requests/<int:request_id>/status/", views.request_status, name="request_status"),
    path("requests/<int:request_id>/handover/", views.confirm_handover, name="confirm_handover"),
    path("requests/<int:request_id>/return/", views.confirm_return, name="confirm_return"),
    path("residents/<int:resident_id>/block/", views.block_resident, name="block_resident"),
    path("requests/<int:request_id>/report/", views.report_resident, name="report_resident"),
    path("push/subscribe/", views.subscribe_push, name="subscribe_push"),
    path("push/unsubscribe/", views.unsubscribe_push, name="unsubscribe_push"),
]
