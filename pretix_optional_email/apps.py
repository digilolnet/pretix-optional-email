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

from django.utils.translation import gettext_lazy as _
from pretix.base.plugins import PluginConfig

from . import __version__


class PluginApp(PluginConfig):
    default = True
    name = "pretix_optional_email"
    verbose_name = "Optional email"

    class PretixPluginMeta:
        name = _("Optional email address")
        author = "Digilol"
        description = _(
            "Lets customers check out without giving an email address. Such orders "
            "get no emails at all; the order page link is the only way back to the "
            "tickets, and customers are told to save it."
        )
        visible = True
        version = __version__
        category = "CUSTOMIZATION"
        compatibility = "pretix>=2025.1.0"

    def ready(self):
        from . import checkout, signals  # NOQA

        checkout.install()
