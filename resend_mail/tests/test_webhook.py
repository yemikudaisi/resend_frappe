import base64
import hashlib
import hmac
import json
import time

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils.password import set_encrypted_password

from resend_mail.delivery import apply_event, event_status
from resend_mail.signature import InvalidSignature, verify

KEY = b"super-secret-key-bytes"
SECRET = "whsec_" + base64.b64encode(KEY).decode()


def sign(body: bytes, msg_id="msg_1", ts=None, key=KEY):
	ts = str(int(ts if ts is not None else time.time()))
	mac = hmac.new(key, f"{msg_id}.{ts}.".encode() + body, hashlib.sha256).digest()
	return {"svix-id": msg_id, "svix-timestamp": ts, "svix-signature": "v1," + base64.b64encode(mac).decode()}


class TestSignature(IntegrationTestCase):
	def test_valid_signature_returns_delivery_id(self):
		body = b'{"type":"email.delivered"}'
		self.assertEqual(verify(SECRET, sign(body), body), "msg_1")

	def test_rotation_accepts_any_listed_signature(self):
		body = b"{}"
		h = sign(body)
		h["svix-signature"] = "v1,AAAA " + h["svix-signature"]
		self.assertEqual(verify(SECRET, h, body), "msg_1")

	def test_rejects_tampered_body_wrong_secret_stale_and_missing(self):
		body = b'{"a":1}'
		with self.assertRaises(InvalidSignature):
			verify(SECRET, sign(body), b'{"a":2}')
		with self.assertRaises(InvalidSignature):
			verify(SECRET, sign(body, key=b"other"), body)
		with self.assertRaises(InvalidSignature):
			verify(SECRET, sign(body, ts=time.time() - 3600), body)
		with self.assertRaises(InvalidSignature):
			verify(SECRET, {}, body)
		with self.assertRaises(InvalidSignature):
			verify(None, sign(body), body)


class TestDelivery(IntegrationTestCase):
	def setUp(self):
		self.addCleanup(frappe.db.rollback)  # tests share one transaction; keep each isolated
		self.account = frappe.get_doc(
			{
				"doctype": "Email Account",
				"email_account_name": "resend-hook",
				"email_id": "hook@resend-hook.test",
				"service": "Resend",
				"awaiting_password": 1,
			}
		).insert(ignore_permissions=True).name
		self.comm = frappe.get_doc(
			{
				"doctype": "Communication",
				"communication_type": "Communication",
				"communication_medium": "Email",
				"sent_or_received": "Sent",
				"subject": "Hello PO",
				"delivery_status": "Sent",
			}
		).insert(ignore_permissions=True).name
		self.queue = self._queue("mid-111@frappe.test", "buyer@example.test", self.comm)

	def _queue(self, message_id, recipient, communication=None):
		return frappe.get_doc(
			{
				"doctype": "Email Queue",
				"sender": "hook@resend-hook.test",
				"message": "Subject: Hello PO\n\nbody",
				"message_id": message_id,
				"status": "Sent",
				"email_account": self.account,
				"communication": communication,
				"recipients": [{"recipient": recipient, "status": "Sent"}],
			}
		).insert(ignore_permissions=True).name

	def _event(self, kind, **data):
		base = {"email_id": "re_1", "message_id": "<mid-111@frappe.test>", "to": ["buyer@example.test"], "subject": "Hello PO"}
		return {"type": kind, "data": {**base, **data}}

	def _state(self):
		return (
			frappe.db.get_value("Email Queue", self.queue, ["resend_status", "resend_email_id", "resend_detail"], as_dict=True),
			frappe.db.get_value("Communication", self.comm, "delivery_status"),
		)

	def test_bounce_matched_by_message_id_updates_queue_and_communication(self):
		bounce = {"type": "Permanent", "subType": "Suppressed", "message": "mailbox unavailable"}
		self.assertEqual(apply_event(self.account, "e1", self._event("email.bounced", bounce=bounce)), "Applied")
		q, comm = self._state()
		self.assertEqual((q.resend_status, q.resend_email_id, comm), ("Bounced", "re_1", "Bounced"))
		self.assertIn("mailbox unavailable", q.resend_detail)

	def test_transient_bounce_is_soft(self):
		self.assertEqual(event_status("email.bounced", {"bounce": {"type": "Transient"}}), "Soft-Bounced")
		self.assertEqual(event_status("email.complained", {}), "Marked As Spam")
		self.assertIsNone(event_status("email.sent", {}))

	def test_late_delivered_does_not_hide_a_bounce(self):
		apply_event(self.account, "e1", self._event("email.bounced", bounce={"type": "Permanent"}))
		self.assertEqual(apply_event(self.account, "e2", self._event("email.delivered")), "No Change")
		self.assertEqual(self._state()[1], "Bounced")

	def test_falls_back_to_recipient_when_message_id_was_rewritten(self):
		ev = self._event("email.complained", message_id="<rewritten@resend>")
		self.assertEqual(apply_event(self.account, "e3", ev), "Applied")
		self.assertEqual(self._state()[1], "Marked As Spam")

	def test_unmatched_event_is_logged_not_applied(self):
		ev = self._event("email.bounced", message_id="<nope@x>", to=["stranger@example.test"])
		self.assertEqual(apply_event(self.account, "e4", ev), "Unmatched")
		self.assertEqual(frappe.db.get_value("Resend Event Log", "e4", "outcome"), "Unmatched")
		self.assertEqual(self._state()[1], "Sent")

	def test_webhook_rejects_bad_signature_and_non_resend_account(self):
		from resend_mail import api

		frappe.set_user("Guest")
		try:
			frappe.local.request = frappe._dict(get_data=lambda: b"{}", headers={})
			with self.assertRaises(frappe.AuthenticationError):
				api.webhook(account=self.account)  # no secret / signature
			with self.assertRaises(frappe.AuthenticationError):
				api.webhook(account="Notifications")  # not a Resend account
		finally:
			frappe.set_user("Administrator")

	def test_webhook_end_to_end_and_duplicate(self):
		from resend_mail import api

		set_encrypted_password("Email Account", self.account, SECRET, "resend_webhook_secret")
		body = json.dumps(self._event("email.complained")).encode()
		frappe.local.request = frappe._dict(get_data=lambda: body, headers=sign(body, msg_id="msg_e2e"))
		self.assertEqual(api.webhook(account=self.account), {"outcome": "Applied"})
		self.assertEqual(api.webhook(account=self.account), {"outcome": "Duplicate"})
		self.assertEqual(self._state()[1], "Marked As Spam")
