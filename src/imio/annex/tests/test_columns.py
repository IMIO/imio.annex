# -*- coding: utf-8 -*-

from imio.annex.columns import PrettyLinkColumn
from imio.annex.tests.base import BaseTestCase


class TestPrettyLinkColumn(BaseTestCase):
    """Test imio.annex.columns.PrettyLinkColumn."""

    def test_getPrettyLink(self):
        """The link to the annex has an id, an url ending with "#<anchor>" points to it."""
        annex = self._add_annex()
        column = PrettyLinkColumn(self.folder, self.request, None)
        self.assertIn(
            "<a class='pretty_link' id='annex-{0}' ".format(annex.UID()),
            column.getPrettyLink(annex),
        )
        # the id of the next annex is its own
        annex2 = self._add_annex(title="Annex 2")
        self.assertIn(
            "<a class='pretty_link' id='annex-{0}' ".format(annex2.UID()),
            column.getPrettyLink(annex2),
        )
