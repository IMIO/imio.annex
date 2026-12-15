from collective.iconifiedcategory.utils import get_category_icon_url
from collective.iconifiedcategory.utils import get_category_object
from imio.annex import HAS_DOCUMENTVIEWER
from imio.prettylink.adapters import PrettyLinkAdapter
from zope.i18n import translate


class AnnexPrettyLinkAdapter(PrettyLinkAdapter):
    """ """

    # computed by _leadingIcons, that is not called when showIcons is False
    is_preview = False

    def _get_url(self):
        """ """
        if self.is_preview:
            url = self.context.absolute_url()
            return f"{url}/documentviewer#document/#/p1"
        else:
            return super()._get_url()

    def _leadingIcons(self):
        """
        Manage icons to display before the annex title.
        """
        res = []
        parent = self.context.aq_parent
        # None while the annex is not (yet) in the categorized elements of its parent
        element = parent.categorized_elements.get(self.context.UID())
        self.infos = parent.unrestrictedTraverse("@@categorized-childs-infos")

        # preview in progress
        if element and element["preview_status"] == "in_progress":
            res.append(
                (
                    "@@iconresolver/hourglass-split",
                    translate(
                        "The document is currently under conversion, "
                        "please refresh the page in a few minutes",
                        domain="collective.iconifiedcategory",
                        context=self.request,
                    ),
                )
            )
        # category icon
        category = get_category_object(self.context, self.context.content_category)
        category_url = get_category_icon_url(category)
        res.append((category_url, category.title))

        # is a preview, store is_preview as it is reused in _get_url
        self.is_preview = bool(
            HAS_DOCUMENTVIEWER and element and self.infos.show_preview(element)
        )
        if self.is_preview:
            res.append(
                (
                    "@@iconresolver/contenttype/file",
                    translate(
                        "Preview",
                        domain="collective.iconifiedcategory",
                        context=self.request,
                    ),
                )
            )
        return res
