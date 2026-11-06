import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

SERVICE = "Resend"

CUSTOM_FIELDS = {
	"Email Account": [
		{
			"fieldname": "resend_section",
			"fieldtype": "Section Break",
			"label": "Resend",
			"insert_after": "service",
			"depends_on": f'eval: doc.service == "{SERVICE}"',
		},
		{
			"fieldname": "resend_help",
			"fieldtype": "HTML",
			"insert_after": "resend_section",
			"depends_on": f'eval: doc.service == "{SERVICE}"',
			"options": (
				"<p class='text-muted'>Paste your Resend <b>API key</b> in the Password field below. "
				"The Email Address must belong to a domain verified in your "
				"<a href='https://resend.com/domains' target='_blank'>Resend dashboard</a>. "
				"Add one Email Account per API key / sending domain.</p>"
			),
		},
		{
			"fieldname": "resend_webhook_secret",
			"fieldtype": "Password",
			"label": "Webhook Signing Secret",
			"insert_after": "resend_help",
			"depends_on": f'eval: doc.service == "{SERVICE}"',
			"description": "From the webhook you add in Resend (starts with whsec_). Needed to track bounces and complaints.",
		},
	],
	# Filled in by the webhook; read-only so nobody edits delivery history by hand.
	"Email Queue": [
		{
			"fieldname": "resend_section",
			"fieldtype": "Section Break",
			"label": "Resend delivery",
			"insert_after": "error",
			"collapsible": 1,
			"depends_on": "eval: doc.resend_email_id",
		},
		{"fieldname": "resend_email_id", "fieldtype": "Data", "label": "Resend Email ID", "read_only": 1, "insert_after": "resend_section"},
		{"fieldname": "resend_status", "fieldtype": "Data", "label": "Resend Status", "read_only": 1, "in_standard_filter": 1, "in_list_view": 1, "insert_after": "resend_email_id"},
		{"fieldname": "resend_detail", "fieldtype": "Small Text", "label": "Resend Detail", "read_only": 1, "insert_after": "resend_status"},
	],
}


def after_install():
	"""Idempotent: offer "Resend" in the Email Account Service dropdown and add its help section."""
	create_custom_fields(CUSTOM_FIELDS, update=True)
	add_service_option()


def add_service_option():
	options = frappe.get_meta("Email Account").get_field("service").options or ""
	if SERVICE in options.split("\n"):
		return
	frappe.make_property_setter(
		{
			"doctype": "Email Account",
			"fieldname": "service",
			"property": "options",
			"value": f"{options}\n{SERVICE}",
			"property_type": "Text",
		}
	)
