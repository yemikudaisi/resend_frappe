// Adds "Resend" to the Email Account service presets. Core's email_account.js loads first and
// defines frappe.email_defaults; the service handler there copies these onto the form.
frappe.email_defaults = frappe.email_defaults || {};
frappe.email_defaults["Resend"] = {
	enable_incoming: 0,
	enable_outgoing: 1,
	use_imap: 0,
	login_id_is_different: 1,
	login_id: "resend",
	smtp_server: "smtp.resend.com",
	smtp_port: 587,
	use_tls: 1,
	use_ssl_for_outgoing: 0,
	always_use_account_email_id_as_sender: 1,
};

frappe.ui.form.on("Email Account", {
	refresh(frm) {
		const resend = frm.doc.service === "Resend";
		frm.set_df_property("password", "label", resend ? __("API Key") : __("Password"));
	},
	service(frm) {
		frm.trigger("refresh");
	},
});
