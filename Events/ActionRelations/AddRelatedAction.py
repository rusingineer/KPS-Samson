# -*- coding: utf-8 -*-
#############################################################################
##
## Copyright (C) 2006-2012 Chuk&Gek and Vista Software. All rights reserved.
## Copyright (C) 2012-2023 SAMSON Group. All rights reserved.
##
#############################################################################
##
## Это программа является свободным программным обеспечением.
## Вы можете использовать, распространять и/или модифицировать её согласно
## условиям GNU GPL версии 3 или любой более поздней версии.
##
#############################################################################
from PyQt4 import QtGui
from PyQt4.QtCore import Qt

from library.InDocTable import CInDocTableModel, CIntInDocTableCol, CTextInDocTableCol, CBoolInDocTableCol
from library.DialogBase import CDialogBase
from library.Utils import forceBool, forceRef, forceInt
from Events.Action import CActionTypeCache
from Ui_AddRelatedAction import Ui_AddRelatedAction


class CAddRelatedAction(CDialogBase, Ui_AddRelatedAction):
  
    def __init__(self, parent, masterId=None):
        CDialogBase.__init__(self, parent)
        self.setupUi(self)
        self.selectedActionTypeIdList = []
        self.addModels('ActionTypes', CActionsModel(self))
        self.setModels(self.tblActionTypes, self.modelActionTypes, self.selectionModelActionTypes)
        self.modelActionTypes.loadData(masterId)

    
    def isSelected(self, actionTypeId):
        return actionTypeId in self.selectedActionTypeIdList
    
    
    def setSelected(self, actionTypeId, value):
        present = self.isSelected(actionTypeId)
        if value:
            if not present:
                self.selectedActionTypeIdList.append(actionTypeId)
                return True
        else:
            if present:
                self.selectedActionTypeIdList.remove(actionTypeId)
                return True
        return False
    
    
    def getSelectedList(self):
        result = []
        for actionTypeId in self.selectedActionTypeIdList:
            result.append(actionTypeId)
        return result
    
    def getAmountDict(self):
        amountDict = {}
        items = self.modelActionTypes.items()
        for item in items:
            actionTypeId = forceRef(item.value('id'))
            if actionTypeId in self.selectedActionTypeIdList:
                amountDict[actionTypeId] = forceInt(item.value('amount'))
        return amountDict
        
        
class CActionsModel(CInDocTableModel):
    def __init__(self, parent):
        CInDocTableModel.__init__(self, 'ActionType', 'id', 'master_id', parent)
        self.tbl = parent
        self.addCol(CBoolInDocTableCol(u'Включить', 'include', 10))
        self.addCol(CTextInDocTableCol(u'Код', 'code', 10)).setReadOnly()
        self.addCol(CTextInDocTableCol(u'Наименование', 'name', 10)).setReadOnly()
        self.addCol(CIntInDocTableCol(u'Количество', 'amount', 10, low=1, high=10))
        self.addHiddenCol('id')

    
    def getAmountDict(self):
            return self.cols()[3].getAmountDict()


    def loadData(self, masterId):
        self._items = []
        
        if not masterId:
            self.reset()
            return
        
        parentActionType = CActionTypeCache.getById(masterId)
        reqActionTypes = parentActionType.getRelatedActionTypes()
        
        db = QtGui.qApp.db
        tableActionType_Relations = db.table('ActionType_Relations')
        tableActionType = db.table('ActionType')
        table = tableActionType_Relations.leftJoin(tableActionType, tableActionType['id'].eq(tableActionType_Relations['related_id']))
        cols = [
            tableActionType['name'],
            tableActionType['code'],
            tableActionType_Relations['amount'],
            'FALSE as include',
            tableActionType['id']
        ]

        cond = [
            tableActionType['deleted'].eq(0),
            tableActionType_Relations['master_id'].eq(masterId),
            tableActionType_Relations['related_id'].isNotNull(),
        ]
        
        order = 'ActionType_Relations.idx'
        self._items = db.getRecordList(table, cols, cond, order)
        self.reset()
    
    
    def setData(self, index, value, role=Qt.EditRole):
        result = CInDocTableModel.setData(self, index, value, role)
        if role == Qt.CheckStateRole:
            column = index.column()
            row = index.row()
            if column == 0:
                items = self.items()
                record = items[row]
                self.tbl.setSelected(forceRef(record.value('id')), forceBool(value))
        return result
        