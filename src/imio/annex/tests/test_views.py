# -*- coding: utf-8 -*-

from AccessControl import Unauthorized
from imio.annex.browser.views import DownloadElementsAnnexesBatchActionForm
from imio.annex.browser.views import ExportPDFBatchActionForm
from imio.annex.browser.views import LARGE_ZIP_FILE_MESSAGE
from imio.annex.tests.base import BaseTestCase
from imio.annex.utils import concatenate_pdf
from plone import api
from Products.statusmessages.interfaces import IStatusMessage
from PyPDF2 import PdfFileReader

import io
import zipfile


def _raise_large_zip_file(*args):
    raise zipfile.LargeZipFile


class TestExportPDFForm(BaseTestCase):
    """Test imio.annex.browser.views.ExportPDFForm."""

    def setUp(self):
        super(TestExportPDFForm, self).setUp()
        self.annex1 = self._add_annex(title="Annex 1")
        self.annex2 = self._add_annex(title="Annex 2")
        self.txt_annex = self._add_annex(title="Text annex", annex_file=self.file_txt)
        self.form = self.folder.restrictedTraverse("@@export-pdf-form")

    def _num_pages(self, res):
        res.seek(0)
        return PdfFileReader(res, strict=False).getNumPages()

    def test_handleApply(self):
        """Selected annexes are exported as a single PDF."""
        self.request["form.widgets.elements"] = [
            self.annex1.getId(),
            self.annex2.getId(),
        ]
        self.form.update()
        res = self.form.handleApply(self.form, None)
        # every annex is a single page PDF
        self.assertEqual(self._num_pages(res), 2)

    def test__check_data(self):
        """A disabled element may not be selected, even by forging the form."""
        self.request["form.widgets.elements"] = [self.txt_annex.getId()]
        self.form.update()
        self.assertRaises(Unauthorized, self.form.handleApply, self.form, None)

    def test__do_export_pdf(self):
        """two_sided adds a blank page after elements ending on a recto."""
        self.form.update()
        data = {
            "elements": [self.annex1.getId(), self.annex2.getId()],
            "two_sided": False,
        }
        self.assertEqual(self._num_pages(self.form._do_export_pdf(data)), 2)
        data["two_sided"] = True
        # a blank page is added after annex1, none after the last element
        self.assertEqual(self._num_pages(self.form._do_export_pdf(data)), 3)
        # a single element is returned as is
        data["elements"] = [self.annex1.getId()]
        self.assertEqual(
            self.form._do_export_pdf(data).getvalue(), self.annex1.file.data
        )

    def test__check_auth(self):
        """_may_export is the hook used to protect the form."""
        self.assertTrue(self.form._may_export())
        self.form._may_export = lambda: False
        self.assertRaises(Unauthorized, self.form.update)
        self.assertRaises(Unauthorized, self.form.handleApply, self.form, None)

    def test_render(self):
        """The generated PDF is returned as an attachment,
        cancelling redirects to the context."""
        self.form.update()
        self.assertIn("export-pdf-form", self.form.render())
        self.form.handleCancel(self.form, None)
        self.assertEqual(self.form.render(), "")
        self.assertEqual(
            self.request.RESPONSE.getHeader("location"), self.folder.absolute_url()
        )
        self.form._do_export_pdf(
            {"elements": [self.annex1.getId()], "two_sided": False}
        )
        self.assertEqual(len(self.form.render()) > 0, True)
        self.assertEqual(
            self.request.RESPONSE.getHeader("content-disposition"),
            "attachment;filename=export_pdf_folder.pdf",
        )


class TestExportZipForm(BaseTestCase):
    """Test imio.annex.browser.views.ExportZipForm."""

    def setUp(self):
        super(TestExportZipForm, self).setUp()
        self.annex1 = self._add_annex(title="Annex 1")
        self.annex2 = self._add_annex(title="Annex 2")
        self.txt_annex = self._add_annex(title="Text annex", annex_file=self.file_txt)
        self.form = self.folder.restrictedTraverse("@@export-zip-form")

    def _zip_names(self, data):
        return sorted(zipfile.ZipFile(io.BytesIO(data)).namelist())

    def test_fields(self):
        """Every annex is selectable, two_sided is useless for a Zip file."""
        self.form.update()
        self.assertEqual(list(self.form.fields.keys()), ["elements"])
        self.assertEqual(
            [term.token for term in self.form.widgets["elements"].terms],
            [self.annex1.getId(), self.annex2.getId(), self.txt_annex.getId()],
        )

    def test_handleApply(self):
        """Selected annexes are zipped, same filenames are made unique."""
        self.request["form.widgets.elements"] = [
            self.annex1.getId(),
            self.annex2.getId(),
            self.txt_annex.getId(),
        ]
        self.form.update()
        res = self.form.handleApply(self.form, None)
        self.assertEqual(self._zip_names(res), ["file-1.pdf", "file.pdf", "file.txt"])
        self.assertEqual(self.form.render(), res)
        self.assertEqual(
            self.request.RESPONSE.getHeader("content-disposition"),
            "attachment;filename=folder.zip",
        )

    def test__do_export_max_total_size(self):
        """Nothing is exported when the total size is exceeded."""
        self.form.update()
        self.form.MAX_TOTAL_SIZE = self.annex1.file.size
        self.assertIsNotNone(self.form._do_export({"elements": [self.annex1.getId()]}))
        del self.request.other["zip_file_content"]
        self.assertIsNone(
            self.form._do_export(
                {"elements": [self.annex1.getId(), self.annex2.getId()]}
            )
        )
        self.assertNotIn("zip_file_content", self.request)

    def test__do_export_large_zip_file(self):
        """Nothing is exported and an error is displayed when zipping
        raises LargeZipFile."""
        self.form.update()
        self.form._zip_path = _raise_large_zip_file
        self.assertIsNone(self.form._do_export({"elements": [self.annex1.getId()]}))
        self.assertNotIn("zip_file_content", self.request)
        self.assertEqual(
            [msg.message for msg in IStatusMessage(self.request).show()],
            [LARGE_ZIP_FILE_MESSAGE],
        )


class TestExportPDFBatchActionForm(BaseTestCase):
    """Test imio.annex.browser.views.ExportPDFBatchActionForm."""

    def setUp(self):
        super(TestExportPDFBatchActionForm, self).setUp()
        self.annex1 = self._add_annex(title="Annex 1")
        self.txt_annex = self._add_annex(title="Text annex", annex_file=self.file_txt)
        self.folder2 = api.content.create(
            id="folder2", type="Folder", title="Folder 2", container=self.portal
        )
        self.annex2 = api.content.create(
            type="annex",
            title="Annex 2",
            file=self.file_pdf,
            container=self.folder2,
            content_category="config_-_group-1_-_category-1-1",
            to_print=False,
            confidential=False,
            publishable=False,
        )

    def _form(self, uids, update=True, **attrs):
        form = ExportPDFBatchActionForm(self.portal, self.request)
        form.brains = api.content.find(UID=uids, sort_on="id")
        for name, value in attrs.items():
            setattr(form, name, value)
        if update:
            form.update()
        return form

    def _num_pages(self, res):
        res.seek(0)
        return PdfFileReader(res, strict=False).getNumPages()

    def test_annexes_field(self):
        """Field "annexes" lists annexes of selected elements, non PDF annexes
        are disabled, every selectable annexes are selected by default,
        only selected annexes are exported, in the selected order."""
        form = self._form([self.folder.UID(), self.folder2.UID()])
        self.assertTrue(form.do_apply)
        self.assertEqual(form.annexes, [self.annex1, self.annex2])
        self.assertEqual(
            [term.token for term in form.fields["annexes"].field.value_type.vocabulary],
            [self.annex1.UID(), self.txt_annex.UID(), self.annex2.UID()],
        )
        self.assertEqual(
            form.fields["annexes"].field.default, [self.annex1.UID(), self.annex2.UID()]
        )
        self.assertTrue(form.widgets["annexes"].sortable)
        # parent title is displayed in term title
        self.assertIn("Folder 2", form.annexes_terms[-1].title)
        rendered = form.render()
        self.assertIn("form-widgets-annexes", rendered)
        self.assertIn("form-widgets-two_sided", rendered)
        self.assertEqual(self._num_pages(form._apply()), 2)
        # a single annex is returned as is
        self.assertEqual(
            form._apply(annexes=[self.annex2.UID()]).getvalue(), self.annex2.file.data
        )
        # selected order is kept
        self.assertEqual(
            form._selected_annexes([self.annex2.UID(), self.annex1.UID()]),
            [self.annex2, self.annex1],
        )
        # a disabled (or unknown) annex may not be exported
        self.assertRaises(Unauthorized, form._apply, annexes=[self.txt_annex.UID()])

    def test_concatenate_pdf_repeated_element(self):
        """An element may be repeated: the blank page is managed by position, not by element."""
        get_content = lambda annex: annex.file.data  # noqa
        # a blank page after the first annex1 (1 page), none after the last one
        self.assertEqual(
            self._num_pages(
                concatenate_pdf([self.annex1, self.annex1], get_content, True)
            ),
            3,
        )
        self.assertEqual(
            self._num_pages(
                concatenate_pdf([self.annex1, self.annex1], get_content, False)
            ),
            2,
        )

    def test__apply_read_error(self):
        """An unreadable PDF stops the export and its element is kept for the redirection."""
        form = self._form([self.folder.UID(), self.folder2.UID()])
        form._annex_content = lambda annex: (
            "not a pdf" if annex == self.annex2 else annex.file.data
        )
        self.assertIsNone(form._apply())
        self.assertEqual(
            self.request.get("export_pdf_error_url"), self.folder2.absolute_url()
        )

    def test__update_nothing_to_export(self):
        """Action can not be applied when selected elements have no PDF annex."""
        folder3 = api.content.create(
            id="folder3", type="Folder", title="Folder 3", container=self.portal
        )
        form = self._form([folder3.UID()])
        self.assertEqual(form.annexes, [])
        self.assertFalse(form.do_apply)

    def test__excluded_elements(self):
        """Elements for which _check_element gives a reason are not exported."""
        uids = [self.folder.UID(), self.folder2.UID()]
        form = self._form(uids)
        self.assertEqual(form._excluded_elements(), [])
        self.assertEqual(form.annexes, [self.annex1, self.annex2])
        form = self._form(
            uids,
            CHECK_ELEMENTS=True,
            _check_element=lambda obj: obj.getId() == "folder" and "Excluded" or None,
        )
        self.assertEqual(form._excluded_elements(), [(self.folder, "Excluded")])
        self.assertEqual(form.annexes, [self.annex2])
        self.assertIn("Excluded", form.description)
        # annexes of excluded elements may not be exported
        self.assertRaises(Unauthorized, form._apply, annexes=[self.annex1.UID()])

    def test__apply_max_total_size(self):
        """Size of selected annexes is checked when applying."""
        form = self._form(
            [self.folder.UID(), self.folder2.UID()],
            _max_total_size=lambda: self.annex1.file.size,
        )
        self.assertTrue(form.do_apply)
        self.assertIsNone(form._apply())
        self.assertNotIn("pdf_file_content", self.request)
        self.assertEqual(
            [msg.message for msg in IStatusMessage(self.request).show()],
            ["export_pdf_too_large_error"],
        )
        self.assertEqual(self._num_pages(form._apply(annexes=[self.annex1.UID()])), 1)

    def test__apply_two_sided(self):
        """two_sided adds a blank page after every element but the last, even a repeated one."""
        form = self._form([], update=False)
        form.annexes = [self.annex1, self.annex2, self.annex1, self.annex2]
        # 4 single page annexes and 3 blank pages
        self.assertEqual(self._num_pages(form._apply(two_sided=True)), 7)


class TestDownloadElementsAnnexesBatchActionForm(BaseTestCase):
    """Test imio.annex.browser.views.DownloadElementsAnnexesBatchActionForm."""

    def setUp(self):
        super(TestDownloadElementsAnnexesBatchActionForm, self).setUp()
        self._add_annex(title="Annex 1")
        self._add_annex(title="Annex 2", annex_file=self.file_txt)
        self.folder2 = api.content.create(
            id="folder2", type="Folder", title="Folder 2", container=self.portal
        )
        api.content.create(
            type="annex",
            title="Annex 3",
            file=self.file_pdf,
            container=self.folder2,
            content_category="config_-_group-1_-_category-1-1",
            to_print=False,
            confidential=False,
            publishable=False,
        )

    def _form(self, uids):
        form = DownloadElementsAnnexesBatchActionForm(self.portal, self.request)
        form.brains = api.content.find(UID=uids, sort_on="id")
        form.update()
        return form

    def _zip_names(self, data):
        return sorted(zipfile.ZipFile(io.BytesIO(data)).namelist())

    def test__apply(self):
        """By default annexes are stored at the same level in the Zip file,
        same filenames are made unique, with "annexes_by_folder",
        annexes of each element are stored in a separate folder."""
        form = self._form([self.folder.UID(), self.folder2.UID()])
        self.assertTrue(form.do_apply)
        self.assertIn("annexes_by_folder", form.fields)
        self.assertEqual(len(form.annexes), 3)
        self.assertEqual(
            self._zip_names(form._apply(annexes_by_folder=False)),
            ["file-1.pdf", "file.pdf", "file.txt"],
        )
        self.assertEqual(
            self._zip_names(form._apply(annexes_by_folder=True)),
            ["folder/file.pdf", "folder/file.txt", "folder2/file.pdf"],
        )
        self.assertEqual(
            self.request.RESPONSE.getHeader("content-disposition"),
            "attachment;filename=plone.zip",
        )

    def test_annexes_field(self):
        """Field "annexes" lists annexes of selected elements, every
        downloadable annexes are selected by default, only selected
        annexes are downloaded."""
        form = self._form([self.folder.UID(), self.folder2.UID()])
        annex_uids = [annex.UID() for annex in form.annexes]
        self.assertEqual(
            [term.token for term in form.fields["annexes"].field.value_type.vocabulary],
            annex_uids,
        )
        self.assertEqual(form.fields["annexes"].field.default, annex_uids)
        # parent title is displayed in term title
        self.assertIn("Folder 2", form.annexes_terms[-1].title)
        rendered = form.render()
        self.assertIn("form-widgets-annexes", rendered)
        self.assertIn("form-widgets-annexes_by_folder", rendered)
        self.assertEqual(
            self._zip_names(form._apply(annexes=annex_uids[1:2])), ["file.txt"]
        )
        # a disabled (or unknown) annex may not be downloaded
        form.annexes = form.annexes[1:]
        self.assertRaises(Unauthorized, form._apply, annexes=annex_uids[0:1])

    def test__apply_max_total_size(self):
        """When total size is exceeded, the action is still available so
        the user can unselect annexes, size of selected annexes is checked
        when applying."""
        form = DownloadElementsAnnexesBatchActionForm(self.portal, self.request)
        form.brains = api.content.find(
            UID=[self.folder.UID(), self.folder2.UID()], sort_on="id"
        )
        txt_size = [
            a for a in self.folder.objectValues() if a.file.filename == "file.txt"
        ][0].file.size
        form._max_total_size = lambda: txt_size
        form.update()
        self.assertTrue(form.do_apply)
        self.assertIn("warn_filesize", form.description)
        txt_uid = [
            annex.UID() for annex in form.annexes if annex.file.filename == "file.txt"
        ]
        self.assertIsNone(form._apply(annexes=[annex.UID() for annex in form.annexes]))
        self.assertNotIn("zip_file_content", self.request)
        self.assertEqual(
            [msg.message for msg in IStatusMessage(self.request).show()],
            ["download_annexes_zip_too_large_error"],
        )
        self.assertEqual(self._zip_names(form._apply(annexes=txt_uid)), ["file.txt"])

    def test__apply_large_zip_file(self):
        """When zipping raises LargeZipFile, the user is redirected with
        an error, the response is not served as a Zip file."""
        form = self._form([self.folder.UID(), self.folder2.UID()])
        form._zip_path = _raise_large_zip_file
        form._apply()
        self.assertNotIn("zip_file_content", self.request)
        self.assertNotEqual(
            self.request.RESPONSE.getHeader("content-type"), "application/zip"
        )
        self.assertIsNone(self.request.RESPONSE.getHeader("content-disposition"))
        self.assertEqual(
            self.request.RESPONSE.getHeader("location"), self.portal.absolute_url()
        )
        self.assertEqual(
            [msg.message for msg in IStatusMessage(self.request).show()],
            [LARGE_ZIP_FILE_MESSAGE],
        )

    def test__zip_path_element_name(self):
        """_zip_folder_name and _zip_filename_prefix may be overridden,
        returned names are made safe."""
        form = self._form([self.folder.UID(), self.folder2.UID()])
        form._zip_folder_name = form._zip_filename_prefix = (
            lambda element: "{0}: {1}/x".format(element.getId(), element.Title())
        )
        self.assertEqual(
            self._zip_names(form._apply(annexes_by_folder=False)),
            [
                "folder- Folder-x - file.pdf",
                "folder- Folder-x - file.txt",
                "folder2- Folder 2-x - file.pdf",
            ],
        )
        self.assertEqual(
            self._zip_names(form._apply(annexes_by_folder=True)),
            [
                "folder- Folder-x/file.pdf",
                "folder- Folder-x/file.txt",
                "folder2- Folder 2-x/file.pdf",
            ],
        )

    def test__safe_zip_name(self):
        """Characters not allowed in filenames are replaced,
        whitespaces are cleaned and length is limited."""
        form = DownloadElementsAnnexesBatchActionForm(self.portal, self.request)
        self.assertEqual(
            form._safe_zip_name('A/B\\C:D*E?F"G<H>I|J'), "A-B-C-D-E-F-G-H-I-J"
        )
        self.assertEqual(form._safe_zip_name(" A \t\n B. "), "A B")
        self.assertEqual(form._safe_zip_name("\xc3\xa9t\xc3\xa9"), "\xe9t\xe9")
        self.assertEqual(len(form._safe_zip_name("x" * 200)), form.MAX_ZIP_NAME_LENGTH)

    def test__update_nothing_to_download(self):
        """Action can not be applied when selected elements have no annex."""
        folder3 = api.content.create(
            id="folder3", type="Folder", title="Folder 3", container=self.portal
        )
        form = self._form([folder3.UID()])
        self.assertEqual(form.annexes, [])
        self.assertFalse(form.do_apply)
