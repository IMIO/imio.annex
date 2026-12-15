from imio.annex.tests.base import BaseTestCase

import re


class TestOrderableCheckBoxWidget(BaseTestCase):
    """Test imio.annex.widgets.checkbox.OrderableCheckBoxWidget."""

    def setUp(self):
        super().setUp()
        self._add_annex(title="PDF annex")
        self._add_annex(title="Text annex", annex_file=self.file_txt)
        form = self.folder.restrictedTraverse("@@export-pdf-form")
        form.update()
        self.widget = form.widgets["elements"]

    def test_items(self):
        """Terms disabled/readonly/description are reported on the items."""
        items = self.widget.items
        self.assertEqual([item["disabled"] for item in items], [False, True])
        self.assertEqual([item["readonly"] for item in items], [False, False])
        self.assertEqual([item["description"] for item in items], ["", ""])
        # the view sets sortable, the widget defaults to False
        self.assertTrue(self.widget.sortable)

    def test_render_odd_even(self):
        """Options get an "odd"/"even" CSS class, first option is "odd"."""
        self._add_annex(title="Third annex")
        form = self.folder.restrictedTraverse("@@export-pdf-form")
        form.update()
        rendered = form.widgets["elements"].render()
        self.assertEqual(
            re.findall(r'<span class="(option [a-z]+)"', rendered),
            ["option odd", "option even", "option odd"],
        )
        # sorted by pat-sortable, odd/even are recomputed after a drag and drop
        self.assertIn('class="options pat-sortable"', rendered)
        self.assertIn(
            'data-pat-sortable="selector: span.option; drop: imioAnnexOrderableStripes"',
            rendered,
        )

    def _toggle(self, rendered):
        return re.search(r'<input class="noborder toggle-all"[^>]*>', rendered).group(0)

    def test_render_select_all(self):
        """The "select all" checkbox (helpers.js) only considers the enabled options,
        no Plone 4 resources."""
        rendered = self.widget.render()
        self.assertIn('class="noborder toggle-all"', rendered)
        self.assertNotIn("toggleSelect", rendered)
        self.assertNotIn("select_all_icon", rendered)
        # the PDF annex (enabled) is not selected, the text annex is disabled
        self.assertNotIn("checked", self._toggle(rendered))
        self.assertNotIn("disabled", self._toggle(rendered))
        # every enabled option is selected
        self.widget.value = [self.widget.items[0]["value"]]
        self.assertIn('checked="checked"', self._toggle(self.widget.render()))
        # nothing enabled: nothing to select
        self.widget.value = []
        for term in self.widget.terms:
            term.disabled = True
        self.assertIn('disabled="disabled"', self._toggle(self.widget.render()))

    def test_render_not_sortable(self):
        """Without sortable, no pat-sortable."""
        self.widget.sortable = False
        rendered = self.widget.render()
        self.assertIn('class="options"', rendered)
        self.assertNotIn("pat-sortable", rendered)
