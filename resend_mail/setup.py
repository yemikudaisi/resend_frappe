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
	]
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
