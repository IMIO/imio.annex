from collective.iconifiedcategory.utils import get_category_icon_url
from imio.annex.adapters import AnnexPrettyLinkAdapter
from imio.annex.testing import ImioAnnexTestCase
from imio.prettylink.interfaces import IPrettyLink
from plone import api


class TestAnnexPrettyLinkAdapter(ImioAnnexTestCase):
    """The preview (documentviewer) cases are in test_documentviewer."""

    def test__get_url(self):
        adapter = IPrettyLink(self.annex)
        self.assertIsInstance(adapter, AnnexPrettyLinkAdapter)
        adapter._leadingIcons()
        self.assertFalse(adapter.is_preview)
        self.assertEqual(
            adapter._get_url(), "http://nohost/plone/folder/annex/@@download"
        )
        # a link without icons (_leadingIcons not called) is not a preview
        adapter = IPrettyLink(self.annex)
        adapter.showIcons = False
        self.assertIn(
            "href='http://nohost/plone/folder/annex/@@download'", adapter.getLink()
        )

    def test__leadingIcons(self):
        icon_url = get_category_icon_url(self.category)
        self.assertTrue(icon_url.startswith("config/group/category/@@images/"))
        self.assertEqual(
            IPrettyLink(self.annex)._leadingIcons(), [(icon_url, "Category")]
        )
        self.assertEqual(
            IPrettyLink(self.annex).getLink(),
            "<a class='pretty_link' title='Annex' href='http://nohost/plone/folder/annex/@@download' "
            "target='_self'><span class='pretty_link_icons'><img title='Category' "
            "src='http://nohost/plone/{}' style=\"width: 16px; height: 16px;\" /></span>"
            "<span class='pretty_link_content'>Annex</span></a>".format(icon_url),
        )
        # conversion in progress (status stored by a viewer): spinner of the iconresolver
        self.folder.categorized_elements[self.annex.UID()][
            "preview_status"
        ] = "in_progress"
        self.folder._p_changed = True
        spinner = IPrettyLink(self.annex)._leadingIcons()[0][0]
        self.assertEqual(spinner, "@@iconresolver/hourglass-split")
        self.assertTrue(api.portal.get_registry_record("plone.icon.hourglass-split"))
        # an annex missing from the categorized elements of its parent: category icon only
        self.uncategorize(self.annex)
        adapter = IPrettyLink(self.annex)
        self.assertEqual(adapter._leadingIcons(), [(icon_url, "Category")])
        self.assertFalse(adapter.is_preview)
