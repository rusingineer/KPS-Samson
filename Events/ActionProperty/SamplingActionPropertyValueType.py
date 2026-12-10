# -*- coding: utf-8 -*-
#############################################################################
##
## Copyright (C) 2006-2012 Chuk&Gek and Vista Software. All rights reserved.
## Copyright (C) 2012-2017 SAMSON Group. All rights reserved.
##
#############################################################################
##
## Это программа является свободным программным обеспечением.
## Вы можете использовать, распространять и/или модифицировать её согласно
## условиям GNU GPL версии 3 или любой более поздней версии.
##
#############################################################################
import re
from PyQt4 import QtGui
from PyQt4.QtCore import QVariant

from library.Utils                 import forceString
from ActionPropertyValueType       import CActionPropertyValueType
from StringActionPropertyValueType import CStringActionPropertyValueType

#wtf - почему не строка?

class CSamplingActionPropertyValueType(CActionPropertyValueType):
    name         = u'Проба'
    variantType  = QVariant.String

    class CPropEditor(QtGui.QLineEdit):
        def __init__(self, action, domain, parent, clientId, eventTypeId):
            QtGui.QLineEdit.__init__(self, parent)


        def setValue(self, value):
            v = forceString(value)
            v = v.replace(u'\x00', u'').replace(u'\ufeff', u'').replace(u'\ufffc', u'')
            self._originalValue = v 
            self.setText(v)


        def value(self):
            currentText = unicode(self.text())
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


    @classmethod
    def getTableName(cls):
        return cls.tableNamePrefix+CStringActionPropertyValueType.name


    def getEditorClass(self):
        return self.CPropEditor
