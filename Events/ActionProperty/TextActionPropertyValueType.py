# -*- coding: utf-8 -*-
#############################################################################
##
## Copyright (C) 2006-2012 Chuk&Gek and Vista Software. All rights reserved.
## Copyright (C) 2012-2020 SAMSON Group. All rights reserved.
##
#############################################################################
##
## Это программа является свободным программным обеспечением.
## Вы можете использовать, распространять и/или модифицировать её согласно
## условиям GNU GPL версии 3 или любой более поздней версии.
##
#############################################################################

import re
from PyQt4.QtCore import QVariant

from library.Utils         import forceString
from library.SpellCheck import CSpellCheckTextEdit
from library.TextEditCompletionMixin import CTextEditCompletionMixin

from ActionPropertyValueType       import CActionPropertyValueType
from StringActionPropertyValueType import CStringActionPropertyValueType


class CTextActionPropertyValueType(CActionPropertyValueType):
    name         = 'Text'
    variantType  = QVariant.String
    preferredHeight = 10
    preferredHeightUnit = 1
    expandingHeight = True

    class CPropEditor(CSpellCheckTextEdit, CTextEditCompletionMixin):
        def __init__(self, action, domain, parent, clientId, eventTypeId):
            CSpellCheckTextEdit.__init__(self, parent)
            CTextEditCompletionMixin.__init__(self)

        def setValue(self, value):
            v = forceString(value)
            v = v.replace(u'\x00', u'').replace(u'\ufeff', u'').replace(u'\ufffc', u'')
            self._originalValue = v 
            self.setPlainText(v)


        def value(self):
            currentText = unicode(self.toPlainText())
            if hasattr(self, '_originalValue') and currentText == self._originalValue:
                return currentText
            
            badChars = u'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\u200b\ufeff\ufffc]'
            cleanedText = re.sub(badChars, u'', currentText)
            cleanedText = cleanedText.rstrip()
            
            return cleanedText


    @staticmethod
    def convertDBValueToPyValue(value):
        return forceString(value)


    convertQVariantToPyValue = convertDBValueToPyValue


    def toInfo(self, context, v):
        return forceString(v) if v else ''


    @classmethod
    def getTableName(cls):
        return cls.tableNamePrefix+CStringActionPropertyValueType.name
