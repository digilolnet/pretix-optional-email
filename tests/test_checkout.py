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

from datetime import timedelta
from decimal import Decimal

import pytest
from django.core import mail
from django.utils.timezone import now
from django_scopes import scopes_disabled
from pretix.base.models import CartPosition, Event, Item, Order, Organizer, Quota
from pretix.testutils.sessions import get_cart_session_key

QUESTIONS = '/digilol/conf/checkout/questions/'
CONFIRM = '/digilol/conf/checkout/confirm/'
HINT = 'will not receive an order confirmation'
NOTICE = 'Save the link to this page.'


@pytest.fixture(autouse=True)
def _no_scopes():
    with scopes_disabled():
        yield


@pytest.fixture
def event(db):
    organizer = Organizer.objects.create(name='Digilol', slug='digilol')
    event = Event.objects.create(
        organizer=organizer, name='Test Conf', slug='conf', currency='EUR',
        date_from=now() + timedelta(days=30), live=True,
        plugins='pretix_optional_email',
    )
    item = Item.objects.create(event=event, name='Ticket', default_price=Decimal('0.00'))
    quota = Quota.objects.create(event=event, name='Tickets', size=10)
    quota.items.add(item)
    return event


@pytest.fixture
def cart(client, event):
    """A free ticket in the cart, so checkout needs no payment step."""
    CartPosition.objects.create(
        event=event, cart_id=get_cart_session_key(client, event),
        item=event.items.get(), price=Decimal('0.00'),
        expires=now() + timedelta(minutes=30),
    )


def _checkout(client, **contact):
    """Submits the contact step, places the order; returns (order, order page)."""
    r = client.post(QUESTIONS, contact, follow=True)
    assert r.redirect_chain, r.content.decode()[:3000]
    confirm_page = client.get(CONFIRM).content.decode()
    r = client.post(CONFIRM, follow=True)
    order = Order.objects.get()
    return order, confirm_page, r.content.decode()


@pytest.mark.django_db
def test_field_is_marked_optional(client, event, cart):
    content = client.get(QUESTIONS).content.decode()
    assert 'Email (optional)' in content
    assert HINT in content


@pytest.mark.django_db
def test_checkout_without_email(client, event, cart):
    order, confirm_page, order_page = _checkout(client, email='')

    assert order.email is None
    assert order.status == Order.STATUS_PAID
    assert mail.outbox == []
    assert 'well-known.pretix.eu' not in confirm_page
    assert NOTICE in order_page
    assert '/digilol/conf/order/{}/{}/'.format(order.code, order.secret) in order_page


@pytest.mark.django_db
def test_empty_field_stays_empty_when_going_back(client, event, cart):
    client.post(QUESTIONS, {'email': ''})
    content = client.get(QUESTIONS).content.decode()
    assert 'well-known.pretix.eu' not in content


@pytest.mark.django_db
def test_checkout_with_email_is_unchanged(client, event, cart):
    order, confirm_page, order_page = _checkout(client, email='buyer@example.com')

    assert order.email == 'buyer@example.com'
    assert 'buyer@example.com' in confirm_page
    assert NOTICE not in order_page
    assert [m.to for m in mail.outbox] == [['buyer@example.com']]


@pytest.mark.django_db
def test_invalid_email_is_still_rejected(client, event, cart):
    for value in ('not-an-email', 'none@well-known.pretix.eu'):
        r = client.post(QUESTIONS, {'email': value})
        assert r.status_code == 200  # form shown again with an error
        assert 'has-error' in r.content.decode()
    assert not Order.objects.exists()


@pytest.mark.django_db
def test_repeated_email_field(client, event, cart):
    event.settings.order_email_asked_twice = True

    r = client.post(QUESTIONS, {'email': 'buyer@example.com', 'email_repeat': ''})
    assert r.status_code == 200  # one filled, one empty: mismatch

    order, _confirm, _page = _checkout(client, email='', email_repeat='')
    assert order.email is None


@pytest.mark.django_db
def test_events_without_the_plugin_still_require_email(client, event, cart):
    event.plugins = ''
    event.save()

    content = client.get(QUESTIONS).content.decode()
    assert 'Email (optional)' not in content
    r = client.post(QUESTIONS, {'email': ''})
    assert r.status_code == 200
    assert not Order.objects.exists()
