import frappe
from frappe.tests import IntegrationTestCase


class TestResendEmailAccount(IntegrationTestCase):
	def _account(self, email, **kw):
		# awaiting_password skips the live SMTP connection test, so this runs offline.
		return frappe.get_doc(
			{
				"doctype": "Email Account",
				"email_account_name": email.split("@")[0],
				"email_id": email,
				"service": "Resend",
				"awaiting_password": 1,
				**kw,
			}
		).insert(ignore_permissions=True)

	def test_resend_is_a_service_option(self):
		self.assertIn("Resend", frappe.get_meta("Email Account").get_field("service").options.split("\n"))

	def test_defaults_point_at_resend_smtp(self):
		acc = self._account("notify@resend-one.test")
		self.assertEqual(acc.smtp_server, "smtp.resend.com")
		self.assertEqual(acc.login_id, "resend")
		self.assertEqual((acc.smtp_port, acc.use_tls, acc.enable_outgoing, acc.enable_incoming), ("2587", 1, 1, 0))

	def test_several_resend_accounts_coexist(self):
		a = self._account("a@resend-a.test")
		b = self._account("b@resend-b.test")
		self.assertNotEqual(a.name, b.name)
		self.assertEqual({a.service, b.service}, {"Resend"})

	def test_ssl_port_switches_transport_to_ssl(self):
		acc = self._account("ssl@resend-ssl.test", smtp_port="2465")
		self.assertEqual((acc.smtp_port, acc.use_ssl_for_outgoing, acc.use_tls), ("2465", 1, 0))
