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

from django.dispatch import receiver
from django.template.loader import get_template
from pretix.multidomain.urlreverse import build_absolute_uri
from pretix.presale.signals import order_info_top


@receiver(order_info_top, dispatch_uid="optional_email_order_info_top")
def save_link_notice(sender, order, request, **kwargs):
    """Orders without email: tell the customer this page is their only way back."""
    if order.email:
        return ''
    return get_template('pretix_optional_email/order_notice.html').render({
        'url': build_absolute_uri(sender, 'presale:event.order', kwargs={
            'order': order.code, 'secret': order.secret,
        }),
    })
