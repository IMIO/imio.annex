from plone import api
from plone.base.interfaces import INonInstallable
from zope.interface import implementer


@implementer(INonInstallable)
class HiddenProfiles:
    def getNonInstallableProfiles(self):
        """Hide the uninstall profile from the site-creation and quickinstaller."""
        return ["imio.annex:uninstall"]


def uninstall(context):
    """Remove annex from types_use_view_action_in_listings, a registry list
    can not be partially purged by registry.xml."""
    key = "plone.types_use_view_action_in_listings"
    types = api.portal.get_registry_record(key, default=None) or []
    if "annex" in types:
        api.portal.set_registry_record(key, [t for t in types if t != "annex"])
