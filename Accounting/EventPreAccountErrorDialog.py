# -*- coding: utf-8 -*-
#############################################################################
##
## Copyright (C) 2012-2026 SAMSON Group. All rights reserved.
##
#############################################################################
##
## Это программа является свободным программным обеспечением.
## Вы можете использовать, распространять и/или модифицировать её согласно
## условиям GNU GPL версии 3 или любой более поздней версии.
##
#############################################################################

from PyQt4 import QtGui
from PyQt4.QtCore import Qt, QVariant, pyqtSignature, QDate

from Events.CreateEvent import editEvent
from F090.F090EditDialog import CF090EditDialog
from F111.F111EditDialog import CF111EditDialog
from library.crbcombobox import CRBComboBox
from library.DialogBase import CDialogBase
from library.InDocTable import CRecordListModel, CInDocTableCol, CDateInDocTableCol, CTextInDocTableCol
from library.SortFilterProxyTableModel import CSortFilterProxyTableModel
from library.Utils import forceRef, forceString, forceBool
from Orgs.Utils import getOrgStructureDescendants
from Registry.RegistryWindow import getEventTypeIdF111, getEventTypeIdF090, getF090ActionIdToEventId, getF090ActionTypeId
from Registry.Utils import canChangePayStatusAdditional, canEditOtherpeopleAction

from Users.Rights import urRegVisibleOwnEventsOnly, urHBVisibleOwnEventsOrgStructureOnly, urRegVisibleOwnEventsOrgStructureOnly, \
    urRegVisibleOwnEventsParentOrgStructureOnly, urHBVisibleOwnEventsParentOrgStructureOnly
                          
from Ui_EventPreAccountErrorDialog import Ui_EventPreAccountErrorDialog


class CEventPreAccountErrorDialog(CDialogBase, Ui_EventPreAccountErrorDialog):
    def __init__(self, parent):
        CDialogBase.__init__(self, parent)
        self.addModels('Items', CPreAccountErrorModel(self))
        self.addModels('ItemsSort', CPreAccountErrorModelSortFilterProxyTableModel(self, self.modelItems))
        self.addObject('actOpenEvent', QtGui.QAction(u'Открыть событие', self))
        self.modelItems = self.modelItemsSort.model()
        self.setupUi(self)
        self.setWindowFlags(self.windowFlags() | Qt.WindowMaximizeButtonHint)
        
        #self.btnPrint.setShortcut('F6')
        self.cmbSpeciality.setShowFields(CRBComboBox.showCodeAndName)
        self.cmbSpeciality.setTable('rbSpeciality')

        self.setModels(self.tblItems, self.modelItemsSort, self.selectionModelItemsSort)
        self.tblItems.enableColsHide()
        self.tblItems.enableColsMove()
        self.tblItems.setSortingEnabled(True)
        self.tblItems.addPopupAction(self.actOpenEvent)
        
        self.modelItems.loadData()
        self.initDefaultFilters()


    def exec_(self):
        result = CDialogBase.exec_(self)
        return result


    def initDefaultFilters(self):
        currentDate = QDate.currentDate()
        prevMonthDate = currentDate.addMonths(-1)
        firstDayPrevMonth = QDate(prevMonthDate.year(), prevMonthDate.month(), 1)

        self.edtEndDateFrom.setDate(firstDayPrevMonth)
        self.edtEndDateTo.setDate(currentDate)
        self.edtReturnDateFrom.setDate(QDate())
        self.edtReturnDateTo.setDate(QDate())
        
        ownEventsOnly = QtGui.qApp.userHasRight(urRegVisibleOwnEventsOnly)
        orgStructureOnly = QtGui.qApp.userHasAnyRight([urRegVisibleOwnEventsOrgStructureOnly, urHBVisibleOwnEventsOrgStructureOnly])
        parentOrgStructureOnly = QtGui.qApp.userHasAnyRight([urRegVisibleOwnEventsParentOrgStructureOnly, urHBVisibleOwnEventsParentOrgStructureOnly])
        
        if QtGui.qApp.userSpecialityId or ownEventsOnly or orgStructureOnly or parentOrgStructureOnly:
            self.cmbPerson.setValue(QtGui.qApp.userId)
        self.cmbPerson.setEnabled(not ownEventsOnly)
        
        if orgStructureOnly:
            self.cmbOrgStructure.setValue(QtGui.qApp.userOrgStructureId)
            self.cmbOrgStructure.setEnabled(False)
            self.cmbPerson.setOrgStructureId(QtGui.qApp.userOrgStructureId)
            
        elif parentOrgStructureOnly:
            parentId = forceRef(QtGui.qApp.db.translate('OrgStructure', 'id', QtGui.qApp.userOrgStructureId, 'parent_id'))
            code = forceString(QtGui.qApp.db.translate('OrgStructure', 'id', parentId, 'code'))
            self.cmbOrgStructure.setOrgId(orgId=QtGui.qApp.currentOrgId(), orgStructureId=parentId, emptyRootName=code)
            self.cmbOrgStructure.setValue(parentId)
            self.cmbPerson.setOrgStructureId(parentId)

        self.updateEndDateFilter()
        self.updateReturnDateFilter()
        self.updateCountLabel()


    def updateEndDateFilter(self):
        dateFrom = self.edtEndDateFrom.date()
        dateTo = self.edtEndDateTo.date()
        if dateFrom.isValid() and dateTo.isValid():
            self.modelItemsSort.setFilter('execDate', (dateFrom, dateTo), CSortFilterProxyTableModel.MatchBetween)
        elif dateFrom.isValid():
            self.modelItemsSort.setFilter('execDate', dateFrom, CSortFilterProxyTableModel.MatchGreaterEqual)
        elif dateTo.isValid():
            self.modelItemsSort.setFilter('execDate', dateTo, CSortFilterProxyTableModel.MatchLessEqual)
        else:
            self.modelItemsSort.removeFilter('execDate')
        self.updateCountLabel()


    def updateReturnDateFilter(self):
        dateFrom = self.edtReturnDateFrom.date()
        dateTo = self.edtReturnDateTo.date()
        if dateFrom.isValid() and dateTo.isValid():
            self.modelItemsSort.setFilter('datetime', (dateFrom, dateTo), CSortFilterProxyTableModel.MatchBetween)
        elif dateFrom.isValid():
            self.modelItemsSort.setFilter('datetime', dateFrom, CSortFilterProxyTableModel.MatchGreaterEqual)
        elif dateTo.isValid():
            self.modelItemsSort.setFilter('datetime', dateTo, CSortFilterProxyTableModel.MatchLessEqual)
        else:
            self.modelItemsSort.removeFilter('datetime')
        self.updateCountLabel()


    def updateCountLabel(self):
        eventIds = set()
        clientIds = set()
        for proxyRow in xrange(self.modelItemsSort.rowCount()):
            record = self.modelItemsSort.getRecordByRow(proxyRow)
            if record:
                eventId = forceRef(record.value('event_id'))
                clientId = forceRef(record.value('client_id'))
                if eventId:
                    eventIds.add(eventId)
                if clientId:
                    clientIds.add(clientId)
        self.lblCount.setText(u'Событий: {} Пациентов: {}'.format(len(eventIds), len(clientIds)))


    @pyqtSignature('')
    def on_cmbOrgStructure_valueChanged(self):
        orgStructureId = forceRef(self.cmbOrgStructure.value())
        if orgStructureId:
            orgStructureList = getOrgStructureDescendants(orgStructureId)
            if orgStructureList:
                self.modelItemsSort.setFilter('orgStructure_id', orgStructureList, CSortFilterProxyTableModel.MatchInList)
            else:
                self.modelItemsSort.setFilter('orgStructure_id', orgStructureId, CSortFilterProxyTableModel.MatchExactly)
        else:
            self.modelItemsSort.removeFilter('orgStructure_id')
        self.updateCountLabel()


    @pyqtSignature('int')
    def on_cmbSpeciality_currentIndexChanged(self, index):
        specialityId = forceRef(self.cmbSpeciality.getValue())
        if specialityId:
            self.modelItemsSort.setFilter('speciality_id', specialityId, CSortFilterProxyTableModel.MatchExactly)
        else:
            self.modelItemsSort.removeFilter('speciality_id')
        self.updateCountLabel()


    @pyqtSignature('int')
    def on_cmbPerson_currentIndexChanged(self, index):
        personId = forceRef(self.cmbPerson.value())
        if personId:
            self.modelItemsSort.setFilter('execPerson_id', personId, CSortFilterProxyTableModel.MatchExactly)
        else:
            self.modelItemsSort.removeFilter('execPerson_id')
        self.updateCountLabel()

    @pyqtSignature('QDate')
    def on_edtEndDateFrom_dateChanged(self, date):
        self.updateEndDateFilter()

    @pyqtSignature('QDate')
    def on_edtEndDateTo_dateChanged(self, date):
        self.updateEndDateFilter()

    @pyqtSignature('QDate')
    def on_edtReturnDateFrom_dateChanged(self, date):
        self.updateReturnDateFilter()

    @pyqtSignature('QDate')
    def on_edtReturnDateTo_dateChanged(self, date):
        self.updateReturnDateFilter()

    @pyqtSignature('QString')
    def on_edtErrorCode_textChanged(self, text):
        errorCode = forceString(text).strip()
        if errorCode:
            self.modelItemsSort.setFilter('error_code', errorCode, CSortFilterProxyTableModel.MatchContains)
        else:
            self.modelItemsSort.removeFilter('error_code')
        self.updateCountLabel()

    @pyqtSignature('QString')
    def on_edtEventId_textChanged(self, text):
        eventIdText = forceString(text).strip()
        if eventIdText:
            self.modelItemsSort.setFilter('event_id', eventIdText, CSortFilterProxyTableModel.MatchContains)
        else:
            self.modelItemsSort.removeFilter('event_id')
        self.updateCountLabel()

    @pyqtSignature('QString')
    def on_edtExternalId_textChanged(self, text):
        externalId = forceString(text).strip()
        if externalId:
            self.modelItemsSort.setFilter('externalId', externalId, CSortFilterProxyTableModel.MatchContains)
        else:
            self.modelItemsSort.removeFilter('externalId')
        self.updateCountLabel()


    @pyqtSignature('')
    def on_actOpenEvent_triggered(self):
        row = self.tblItems.currentIndex().row()
        record = self.modelItemsSort.getRecordByRow(row)
        eventId = forceRef(record.value('event_id'))
        if eventId:
            actionF111 = getEventTypeIdF111(eventId)
            if actionF111:
                dialog = CF111EditDialog(self)
                try:
                    dialog.load(actionF111)
                    if dialog.exec_():
                        pass
                finally:
                    dialog.deleteLater()
            elif getEventTypeIdF090(eventId):
                actionId = getF090ActionIdToEventId(eventId)
                if actionId and canChangePayStatusAdditional(self, 'Action', actionId) and canEditOtherpeopleAction(self, actionId):
                    if forceBool(getF090ActionTypeId(actionId)):
                        dialog = CF090EditDialog(self)
                        try:
                            dialog.load(actionId)
                            dialog.protectWidgetFromEdit(False)
                            dialog.exec_()
                        finally:
                            dialog.deleteLater()
            else:
                editEvent(self, eventId)

    @pyqtSignature('QModelIndex')
    def on_tblItems_doubleClicked(self, index):
        self.on_actOpenEvent_triggered()



class CPreAccountErrorModel(CRecordListModel):
    def __init__(self, parent):
        CRecordListModel.__init__(self, parent)
        self._items = []
        self.addCol(CTextInDocTableCol(u'Код события', 'event_id', 6).setReadOnly())
        self.addExtCol(CInDocTableCol(u'№ истории болезни (амб.к.)', 'externalId', 20).setReadOnly(), QVariant.String)
        self.addExtCol(CInDocTableCol(u'ФИО пациента', 'fullName', 20).setReadOnly(), QVariant.String)
        self.addExtCol(CInDocTableCol(u'Код пациента', 'client_id', 20).setReadOnly(), QVariant.String)
        self.addExtCol(CInDocTableCol(u'Врач', 'personName', 20).setReadOnly(), QVariant.String)
        self.addExtCol(CInDocTableCol(u'Подразделение', 'orgStructure', 20).setReadOnly(), QVariant.String)
        self.addExtCol(CInDocTableCol(u'Даты', 'dates', 20).setReadOnly(), QVariant.String)
        self.addCol(CInDocTableCol(u'Коды ошибок', 'error_code', 20).setReadOnly())
        self.addCol(CInDocTableCol(u'Причины возврата', 'reason', 20).setReadOnly())
        self.addCol(CInDocTableCol(u'Комментарий', 'note', 20).setReadOnly())
        self.addCol(CDateInDocTableCol(u'Дата получения вовзрата', 'datetime', 20).setReadOnly())
        self.addHiddenCol('speciality_id')
        self.addHiddenCol('id')
        self.addHiddenCol('execPerson_id')
        self.addHiddenCol('orgStructure_id')
        self.addHiddenCol('execDate')
    
    
    def loadData(self):
        db = QtGui.qApp.db
        table = db.table('soc_EventPreAccountError')
        tableEvent = db.table('Event')
        tableClient = db.table('Client')
        tablePerson = db.table('vrbPersonWithSpeciality')
        tableOrgStructure = db.table('OrgStructure')
        
        queryTable = table
        queryTable = queryTable.leftJoin(tableEvent, [tableEvent['id'].eq(table['event_id'])])
        queryTable = queryTable.leftJoin(tableClient, [tableClient['id'].eq(tableEvent['client_id'])])
        queryTable = queryTable.leftJoin(tablePerson, [tablePerson['id'].eq(tableEvent['execPerson_id'])])
        queryTable = queryTable.leftJoin(tableOrgStructure, [tableOrgStructure['id'].eq(tablePerson['orgStructure_id'])])
        
        cond = [
            tableEvent['deleted'].eq(0),
            tableClient['deleted'].eq(0),
            tableOrgStructure['deleted'].eq(0),
        ]
        cols = [
            table['id'],
            u'CAST(soc_EventPreAccountError.event_id AS CHAR) as event_id',
            table['error_code'],
            table['reason'],
            table['note'],
            u'Date(soc_EventPreAccountError.datetime) as datetime',
            u'concat_ws(\' \', Client.lastName, Client.firstName, Client.patrName) as fullName',
            tableEvent['externalId'],
            tableEvent['client_id'],
            tableEvent['execPerson_id'],
            u'Date(Event.execDate) as execDate',
            u'IF(Event.execDate is NULL, \'\', concat_ws(\' \', \'с\', Date(Event.setDate), \'по\', Date(Event.execDate))) as dates',
            tablePerson['name'].alias('personName'),
            tablePerson['speciality_id'],
            tablePerson['orgStructure_id'],
            tableOrgStructure['name'].alias('orgStructure'),
        ]
        items = db.getRecordList(queryTable, 
                                cols,
                                where=cond, 
                                order=['soc_EventPreAccountError.event_id'])
        self.setItems(items)
    
    
    def getIdList(self):
        idlist = []
        for row in xrange(self.rowCount()):
            record = self.getRecordByRow(row)
            id = forceRef(record.value('id'))
            proxyIndex = self.index(row, 0)
            data = self.parentWidget.modelPersonnelSort.mapFromSource(proxyIndex).isValid()
            if id and id not in idlist and data:
                idlist.append(id)
        return idlist

    def data(self, index, role=Qt.DisplayRole):
        column = index.column()
        row = index.row()
        if 0 <= row < len(self._items):
            if role == Qt.ToolTipRole and column == self.getColIndex('reason'):
                return forceString(self._items[row].value('reason'))
            elif role == Qt.ToolTipRole and column == self.getColIndex('note'):
                return forceString(self._items[row].value('note'))
            else:
                return CRecordListModel.data(self, index, role)
    
class CPreAccountErrorModelSortFilterProxyTableModel(CSortFilterProxyTableModel):
    def naturalSortKey(self, s):
        import re
        if not isinstance(s, unicode):
            s = str(s)
        return [int(text) if text.isdigit() else text.lower() for text in re.split('(\d+)', s)]
    
    def sort(self, column, order=Qt.AscendingOrder):
        model = self.model()
        col = model._cols[column]
        model._items.sort(key=lambda item: self.naturalSortKey(col.toSortString(item.value(col.fieldName()), item)), reverse=(order==Qt.DescendingOrder))
        self.invalidate()
        model.emitRowsChanged(0, len(model._items) - 1)
        
    def getReadOnly(self):
        return self.model().getReadOnly()