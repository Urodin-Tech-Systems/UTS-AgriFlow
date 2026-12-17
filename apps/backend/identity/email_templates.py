"""Small, reusable transactional email templates."""

from django.utils.html import escape


def transactional_message(*, heading, intro, action_url, action_label, expiry, footer):
    safe_heading = escape(heading)
    safe_intro = escape(intro)
    safe_url = escape(action_url)
    safe_label = escape(action_label)
    safe_expiry = escape(expiry)
    safe_footer = escape(footer)
    text = f"{heading}\n\n{intro}\n\n{action_label}: {action_url}\n\n{expiry}\n\n{footer}"
    html = (
        '<!doctype html><html><body style="font-family:Arial,sans-serif;color:#172033">'
        f"<h2>{safe_heading}</h2><p>{safe_intro}</p>"
        f'<p><a href="{safe_url}" '
        'style="display:inline-block;padding:12px 18px;'
        'background:#145a50;color:#fff;text-decoration:none">'
        f"{safe_label}</a></p>"
        f'<p>{safe_expiry}</p><hr><p style="color:#667085">{safe_footer}</p>'
        "</body></html>"
    )
    return text, html
