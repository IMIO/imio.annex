# -*- coding: utf-8 -*-
"""
imio.annex
----------

Created by mpeeters
:license: GPL, see LICENCE.txt for more details.
"""

from imio.annex.events import ConversionReallyFinishedEvent
from imio.annex.events import ConversionStartedEvent
from Products.CMFCore.WorkflowTool import WorkflowTool
from zope.event import notify


def converter_call(self, *args, **kwargs):
    # collective.documentviewer is optional, this patch is only applied when installed
    from collective.documentviewer.convert import Converter

    notify(ConversionStartedEvent(self.context))
    res = Converter._old___call__(self, *args, **kwargs)
    # in collective.documentviewer, ConversionFinishedEvent is called before
    # information "converting" is set back to "False", we need to have it
    # to update the preview_status
    notify(ConversionReallyFinishedEvent(self.context))
    return res


def jobrunner_queue_it(self):
    self._old_queue_it()
    notify(ConversionStartedEvent(self.object))


def reindex_workflow_variables(self, ob):
    """Do nothing for an element without workflow (annexes, File, Image, ...).
    When an element is added, it is called by WorkflowTool.notifyCreated and
    was doing a complete reindex (reindexObject(idxs=[]) reindexes every
    indexes and metadata) right before the complete index done by
    CMFCatalogAware.handleContentishEvent.
    getWorkflowsFor is used as getCatalogVariablesFor would compute workflow
    variables that the original method computes again."""
    if not self.getWorkflowsFor(ob):
        return
    return WorkflowTool._old__reindexWorkflowVariables(self, ob)
