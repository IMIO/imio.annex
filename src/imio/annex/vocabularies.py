# -*- coding: utf-8 -*-

from collective.iconifiedcategory.config import get_sort_categorized_tab
from collective.iconifiedcategory.utils import get_categorized_elements
from collective.iconifiedcategory.utils import render_filesize
from imio.helpers.content import get_vocab
from plone import api
from Products.CMFPlone.utils import safe_unicode
from zope.i18n import translate
from zope.interface import implementer
from zope.schema.interfaces import IVocabularyFactory
from zope.schema.vocabulary import SimpleTerm
from zope.schema.vocabulary import SimpleVocabulary

import html


@implementer(IVocabularyFactory)
class ContainedAnnexesVocabulary(object):
    """Vocabulary listing the annexes contained in the context, terms may be
    disabled by overriding _check_disable_term."""

    def __call__(
        self,
        context,
        portal_type="annex",
        token_value="id",
        include_portal_type=False,
        include_parent_title=False,
        filters={},
        title_kwargs={},
        **kwargs
    ):
        """When p_include_parent_title, p_title_kwargs are passed to the context
        Title method, so it is possible to manage Title parameters depending
        on context type, p_kwargs are passed to _prepare_annex_infos."""
        portal = api.portal.get()
        portal_url = portal.absolute_url()
        terms = []
        i = 1
        sort_on = (
            "getObjPositionInParent" if get_sort_categorized_tab() is False else None
        )
        annex_infos = self._prepare_annex_infos(
            context,
            get_categorized_elements(
                context, portal_type=portal_type, sort_on=sort_on, filters=filters
            ),
            **kwargs
        )
        if annex_infos:
            categories_vocab = get_vocab(
                context,
                "collective.iconifiedcategory.categories",
                use_category_uid_as_token=True,
            )
            # element title and annex title (with arrow) are rendered in
            # separate tags so it is possible to style it separately
            parent_title = arrow = ""
            if include_parent_title:
                parent_title = (
                    '<span class="contained_annex_parent_title">{0}</span><br>'.format(
                        html.escape(safe_unicode(context.Title(**title_kwargs)), True)
                    )
                )
                arrow = '<span class="titleVisualPadding">➔ </span>'

            for annex_info in annex_infos:
                # term title is annex icon, number and title
                term_title = (
                    '<img src="{0}/{1}" title="{2}" '
                    'width="16px" height="16px"> {3}{4}. {5}'.format(
                        portal_url,
                        annex_info["icon_url"],
                        html.escape(safe_unicode(annex_info["category_title"]), True),
                        (
                            self._portal_type_title(context, annex_info)
                            if include_portal_type
                            else ""
                        ),
                        str(i),
                        html.escape(safe_unicode(annex_info["title"]), True),
                    )
                )
                i += 1
                if annex_info["warn_filesize"]:
                    term_title += " ({0})".format(
                        render_filesize(annex_info["filesize"])
                    )
                term = SimpleTerm(
                    annex_info[token_value], annex_info[token_value], term_title
                )
                term.description = html.escape(
                    safe_unicode(annex_info["description"]), True
                ).replace("\n", "<br>")
                # check if need to disable term, this may complete term.title
                self._check_disable_term(context, annex_info, categories_vocab, term)
                # wrap annex part (including what _check_disable_term added)
                term.title = (
                    '{0}<span class="contained_annex_title">{1}{2}</span>'.format(
                        parent_title, arrow, term.title
                    )
                )
                terms.append(term)
        return SimpleVocabulary(terms)

    def _prepare_annex_infos(self, context, annex_infos, **kwargs):
        """Hook, filter and/or order the listed annexes,
        p_kwargs are the extra parameters received by __call__."""
        return annex_infos

    def _portal_type_title(self, context, annex_info):
        """Translated portal_type title prefixing the term title."""
        return "%s - " % translate(
            api.portal.get().portal_types[annex_info["portal_type"]].title,
            domain="imio.annex",
            context=context.REQUEST,
        )

    def _check_disable_term(self, context, annex_info, categories_vocab, term):
        """By default, disable if not downloadable (only previewable)."""
        term.disabled = False
        if (
            annex_info["show_preview"] == 2
            and not context.get(annex_info["id"]).show_download()
        ):
            term.disabled = True
            term.title += translate(
                " [only previewable]", domain="imio.annex", context=context.REQUEST
            )


ContainedAnnexesVocabularyFactory = ContainedAnnexesVocabulary()


class ExportPDFElementsVocabulary(ContainedAnnexesVocabulary):
    """Annexes that may be exported as a single PDF,
    every non PDF annex is disabled."""

    def _check_disable_term(self, context, annex_info, categories_vocab, term):
        super(ExportPDFElementsVocabulary, self)._check_disable_term(
            context, annex_info, categories_vocab, term
        )
        if term.disabled is False and annex_info["contentType"] != "application/pdf":
            term.disabled = True
            term.title += translate(
                " [PDF required]", domain="imio.annex", context=context.REQUEST
            )


ExportPDFElementsVocabularyFactory = ExportPDFElementsVocabulary()
