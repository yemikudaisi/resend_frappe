import frappe

from resend_mail.setup import SERVICE

SMTP_HOST = "smtp.resend.com"
SMTP_USER = "resend"  # Resend's SMTP username is literally "resend"; the password is the API key.


def apply_resend_defaults(doc, method=None):
	"""Pin a Resend account to Resend's SMTP relay.

	Runs before the controller's validate (which tests the SMTP connection), so the login and host
	are already right when that check happens. Mirrors what core does for Sendgrid."""
	if doc.service != SERVICE:
		return
	doc.enable_outgoing = 1
	doc.enable_incoming = 0
	doc.use_imap = 0
	doc.login_id_is_different = 1
	doc.login_id = SMTP_USER
	doc.smtp_server = SMTP_HOST
	doc.smtp_port = "587"
	doc.use_tls = 1
	doc.use_ssl_for_outgoing = 0
	doc.no_smtp_authentication = 0
	doc.always_use_account_email_id_as_sender = 1
