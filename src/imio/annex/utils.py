# -*- coding: utf-8 -*-

from collective.iconifiedcategory.utils import get_categorized_elements
from imio.annex import HAS_DOCUMENTVIEWER
from io import BytesIO
from plone import api
from PyPDF2 import PdfFileReader
from PyPDF2 import PdfFileWriter
from PyPDF2.errors import PdfReadError
from zope.annotation import IAnnotations


class ExportPDFReadError(PdfReadError):
    """The PDF content of an element can not be read."""

    def __init__(self, element, msg):
        super(ExportPDFReadError, self).__init__(msg)
        self.element = element


def concatenate_pdf(elements, get_content, two_sided=False):
    """Return a BytesIO with the PDF contents of p_elements concatenated, in the given order.

    :param elements: the elements to export, an element may be repeated
    :param get_content: function returning the PDF binary content of an element
    :param two_sided: a blank page is added after an element ending on a recto, except the last one
    :return: a BytesIO, a single element content is returned as is: nothing to read and write
    :raise ExportPDFReadError: holding the element whose content can not be read
    """
    if len(elements) == 1:
        return BytesIO(get_content(elements[0]))
    output_writer = PdfFileWriter()
    for i, element in enumerate(elements, start=1):
        try:
            output_writer.appendPagesFromReader(
                PdfFileReader(BytesIO(get_content(element)), strict=False)
            )
        except PdfReadError as exc:
            raise ExportPDFReadError(element, str(exc))
        # by position, an element may be repeated
        if two_sided and output_writer.getNumPages() % 2 != 0 and i < len(elements):
            output_writer.addBlankPage()
    pdf_file_content = BytesIO()
    output_writer.write(pdf_file_content)
    return pdf_file_content


def get_annex_anchor(uid):
    """Return the id of the link to the annex p_uid in the categorized table,
    so an url ending with "#<anchor>" points to this annex."""
    return u"annex-{0}".format(uid)


if HAS_DOCUMENTVIEWER:
    from collective.documentviewer.settings import GlobalSettings


def get_annexes_to_print(
    container, portal_type=None, sort_on=None, filters={"to_print": True}, caching=True
):
    """ """
    # only annexes converted by collective.documentviewer have printable images
    if not HAS_DOCUMENTVIEWER:
        return []
    res = None
    if caching:
        key = "utils-get_annexes_to_print-%s-%s-%s" % (
            container.UID(),
            portal_type,
            str(filters),
        )
        cache = IAnnotations(container.REQUEST)
        res = cache.get(key, None)

    if res is None:
        res = []
        portal = api.portal.get()
        global_settings = GlobalSettings(portal)
        annexes = get_categorized_elements(
            container,
            result_type="dict",
            sort_on=sort_on,
            portal_type=portal_type,
            filters=filters,
        )
        i = 1
        for annex_infos in annexes:
            # must have been converted successfully
            if not annex_infos["preview_status"] == "converted":
                continue

            # every annex seems right, manage this annex build path to images
            # use unrestrictedTraverse to avoid failing if a folder is private
            # like it is the case for 'Members'
            annexObj = portal.unrestrictedTraverse(annex_infos["relative_url"])
            annex_annotations = IAnnotations(annexObj)
            data = {}
            data["title"] = annexObj.Title()
            annexUID = annexObj.UID()
            data["UID"] = annexObj.UID()
            data["number"] = i
            data["images"] = []
            data["number_of_images"] = annex_annotations["collective.documentviewer"][
                "num_pages"
            ]
            image_format = annex_annotations["collective.documentviewer"][
                "pdf_image_format"
            ]
            # we need to traverse to something like :
            # @@dvpdffiles/c/7/c7e2e8b5597c4dc28cf2dee9447dcf9a/large/dump_1.png
            dvpdffiles = portal.unrestrictedTraverse("@@dvpdffiles")
            filetraverser = dvpdffiles.publishTraverse(container.REQUEST, annexUID[0])
            filetraverser = dvpdffiles.publishTraverse(container.REQUEST, annexUID[1])
            filetraverser = dvpdffiles.publishTraverse(container.REQUEST, annexUID)
            large = filetraverser.publishTraverse(container.REQUEST, "large")
            for image_number in range(data["number_of_images"]):
                realImageNumber = image_number + 1
                large_image_dump = large.publishTraverse(
                    container.REQUEST, "dump_%d.%s" % (realImageNumber, image_format)
                )
                # depending on the fact that we are using 'Blob' or 'File' as storage_type,
                # the 'large' object is different.  Either a Blob ('Blob') or a DirectoryResource ('File')
                if global_settings.storage_type == "Blob":
                    blob = large_image_dump.settings.blob_files[
                        large_image_dump.filepath
                    ]
                    # if we do not check 'readers', the blob._p_blob_committed is sometimes None...
                    blob.readers
                    path = blob._p_blob_committed
                else:
                    path = large_image_dump.context.path
                data["images"].append(
                    {
                        "number": realImageNumber,
                        "path": path,
                    }
                )
            res.append(data)
            i = i + 1
        if caching:
            cache[key] = res
    return res
