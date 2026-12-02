# Copyright 2026 Laurynas Četyrkinas
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""
Makes the email field of the checkout contact form optional.

pretix has no setting or plugin signal for this, but it does support orders
without an email address: when the checkout hands over the reserved value
``settings.PRETIX_EMAIL_NONE_VALUE``, the order is created with
``email=None`` and no emails are ever sent for it. Customers cannot type
that value themselves (pretix bans it in the form), so this module makes
the field optional and substitutes the reserved value for an empty input.

The only way to get at the field is to wrap ``ContactForm.__init__``. That
is deliberately the single place this plugin reaches into pretix internals;
``tests/test_checkout.py`` runs a complete checkout so that a pretix release
which changes the form fails CI instead of failing customers.
"""

from functools import wraps

from django import forms
from django.conf import settings
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _
from pretix.base.validators import EmailBanlistValidator
from pretix.presale.forms.checkout import ContactForm

PLUGIN = 'pretix_optional_email'
EMAIL_FIELDS = ('email', 'email_repeat')


class OptionalEmailField(forms.EmailField):
    """An email field where "left empty" means "order without email"."""

    def __init__(self, **kwargs):
        kwargs['required'] = False
        kwargs.setdefault('validators', [EmailBanlistValidator()])
        super().__init__(**kwargs)

    def clean(self, value):
        return super().clean(value) or settings.PRETIX_EMAIL_NONE_VALUE

    def prepare_value(self, value):
        # Going back to this step must show an empty field again
        return '' if value == settings.PRETIX_EMAIL_NONE_VALUE else value


def make_optional(form):
    for name in EMAIL_FIELDS:
        old = form.fields.get(name)
        if old is None:
            continue
        form.fields[name] = OptionalEmailField(
            label=old.label, help_text=old.help_text, widget=old.widget,
            disabled=old.disabled,
        )
    email = form.fields.get('email')
    if email is not None:
        email.label = _('Email (optional)')
        hint = _(
            'If you leave this empty, you will not receive an order confirmation '
            'or any other email. The link to your order page will then be the '
            'only way to get back to your tickets.'
        )
        email.help_text = (
            format_html('{}<br>{}', email.help_text, hint)
            if email.help_text else hint
        )


def install():
    """Wraps ContactForm.__init__ once; a no-op for events without the plugin."""
    if getattr(ContactForm.__init__, '_optional_email', False):
        return
    original = ContactForm.__init__

    @wraps(original)
    def __init__(self, *args, **kwargs):
        original(self, *args, **kwargs)
        if PLUGIN in self.event.get_plugins():
            make_optional(self)

    __init__._optional_email = True
    ContactForm.__init__ = __init__
