#!/usr/bin/env python
# -*- coding: utf-8 -*-

from __future__ import unicode_literals

import base64, urlparse, json, requests, os, webbrowser

from decimal import Decimal

from PyQt4 import QtGui
from PyQt4.QtCore import Qt, QDate, QAbstractTableModel, QVariant, pyqtSignature, QDateTime, SIGNAL, QDir, QMimeData

from Events.Utils import orderTexts, codeIsPrimary, CFinanceType, getWorkEventTypeFilter
from Exchange.Export import CAbstractExportWizard, CAbstractExportPage2
from Events.CreateEvent import editEvent
from Events.EditDispatcher import getEventFormClass
from F088.F088EditDialog import CF088EditDialog
from F088.F0882022EditDialog import CF0882022EditDialog
from F090.F090EditDialog import CF090EditDialog
from F111.F111EditDialog import CF111EditDialog
from Exchange.Ui_ExportGISOMSPage1 import Ui_ExportGISOMSPage1
from Registry.RegistryWindow import getEventTypeIdF111, getEventTypeIdF090, getF090ActionIdToEventId, getF090ActionTypeId
from Registry.Utils import canChangePayStatusAdditional, canEditOtherpeopleAction
from appendix.fsselnv2.app.ProgressWithLogDialog import CProgressWithLogDialog
from library.DialogBase import CDialogBase

from Accounting.Ui_FpumpDialog import Ui_FpumpDialog
from library.ICDUtils import MKBwithoutSubclassification
from library.MSCAPI import MSCApi
from library.TableModel import CTableModel, CCol, CTextCol, CDateCol, CRefBookCol, CEnumCol
from library.Utils import forceRef, forceString, toVariant, formatSex, formatNameInt, firstMonthDay, \
    exceptionToUnicode, forceDate, forceBool
from library.crbcombobox import CRBComboBox
from library.database     import CRecordCache
from library.database import CTableRecordCache


class CFpumpDialog(CDialogBase, Ui_FpumpDialog):
    def __init__(self, parent):
        CDialogBase.__init__(self, parent)
        self.setupUi(self)
        self.setWindowFlags(self.windowFlags() | Qt.WindowMaximizeButtonHint)
        self.tabWidget.setCurrentIndex(0)

        self.addModels('Events', CEventsTableModel(self))
        self.setModels(self.tblEvents, self.modelEvents, self.selectionModelEvents)

        self.addModels('InfoSEFD', CInfoSEFDTableModel(self))
        self.setModels(self.tblSEFD, self.modelInfoSEFD, self.selectionModelInfoSEFD)

        self.addModels('Accounts', CFPUMPAccountsModel(self))
        self.setModels(self.tblAccounts, self.modelAccounts, self.selectionModelAccounts)

        self.addModels('AccountPatient', CFPUMPAccountPatientModel(self))
        self.setModels(self.tblAccountPatient, self.modelAccountPatient, self.selectionModelAccountPatient)

        self.addModels('AccountSEFD', CFPUMPAccountSEFDModel(self))
        self.setModels(self.tblAccountSEFD, self.modelAccountSEFD, self.selectionModelAccountSEFD)

        self.tblEvents.enableColsHide()
        self.tblEvents.enableColsMove()
        self.tblEvents.setSelectionMode(QtGui.QAbstractItemView.ExtendedSelection)
        self.tblEvents.verticalHeader().setResizeMode(QtGui.QHeaderView.ResizeToContents)

        self.tblSEFD.enableColsHide()
        self.tblSEFD.enableColsMove()
        self.tblSEFD.setSelectionMode(QtGui.QAbstractItemView.ExtendedSelection)
        self.tblSEFD.verticalHeader().setResizeMode(QtGui.QHeaderView.ResizeToContents)

        self.tblAccounts.enableColsHide()
        self.tblAccounts.enableColsMove()
        self.tblAccounts.setSelectionMode(QtGui.QAbstractItemView.ExtendedSelection)

        self.tblAccountSEFD.verticalHeader().setResizeMode(QtGui.QHeaderView.ResizeToContents)

        currentDate = QDate.currentDate()
        self.edtEventDateFrom.setDate(firstMonthDay(currentDate))
        self.edtEventDateTo.setDate(currentDate)
        self.edtCaseCompletedDateFrom.setDate(firstMonthDay(currentDate))
        self.edtCaseCompletedDateTo.setDate(currentDate)
        self.edtDateFrom.setDate(firstMonthDay(currentDate))
        self.edtDateTo.setDate(currentDate)

        self.selectionModelAccounts.selectionChanged.connect(self.on_selectionModelAccounts_currentRowChanged)

        self.setupPopupMenuEvents()
        self.setupPopupMenuSEFD()
        self.setupPopupMenuAccounts()
        # self.updateEventsList()
        
        self.url = forceString(QtGui.qApp.getGlobalPreference('23:servicesURL'))
        self.map_status_names_to_codes = {
            'не задано': None,
            'черновик': '000',
            'сохранён': '010',
            'распределён в черновик счёта': '100',
            'включён в один счёт': '110',
            'получен ответ от плательщика на один счёт': '120',
            'распределён в черновики нескольких счетов': '200',
            'включен в несколько счетов': '210',
            'получен ответ плательщика но несколько счетов': '220',
            'помещён в «Ошибки счета»': '500',
            'ошибка СЭМД': '401',
            'ошибка сохранения СЭФД': '402'
        }
        self.map_account_status_codes_to_name = {
            'draft': 'Черновик',
            'accountError': 'Системная ошибка формирования счета',
            'generation': 'Счет формируется на стороне МО',
            'generated': 'Счет сформирован на стороне МО',
            'preparingToSent': 'Подготавливается к отправке плательщику',
            'signingByMO': 'Подписание со стороны МО',
            'signedByMO': 'Счет успешно подписан со стороны МО',
            'sent': 'Отправлен',
            'recalculatingMAK': 'Расчет МЭК со стороны Плательщика',
            'generatingPayerPreliminaryAnswer': 'Формирование Предварительного ответа Плательщика',
            'generatedPayerPreliminaryAnswer': 'Предварительный ответ плательщика сформирован',
            'generatingPayerAnswer': 'Формирование Финального ответа Плательщика',
            'generatedPayerAnswer': 'Финальный ответ плательщика сформирован',
            'signingByPayer': 'Подписание Финального ответа Плательщика',
            'signedByPayer': 'Финальный ответ Плательщика подписан',
            'payerPreliminaryAnswered': 'Предварительного ответ отправлен Плательщиком',
            'payerAnswered': 'Финальный ответ отправлен Плательщиком'
        }
        self.map_account_status_names_to_code = {
            'Черновик': 'draft',
            'Системная ошибка формирования счета': 'accountError',
            'Счет формируется на стороне МО': 'generation',
            'Счет сформирован на стороне МО': 'generated',
            'Подготавливается к отправке плательщику': 'preparingToSent',
            'Подписание со стороны МО': 'signingByMO',
            'Счет успешно подписан со стороны МО': 'signedByMO',
            'Отправлен': 'sent',
            'Расчет МЭК со стороны Плательщика': 'recalculatingMAK',
            'Формирование Предварительного ответа Плательщика': 'generatingPayerPreliminaryAnswer',
            'Предварительный ответ плательщика сформирован': 'generatedPayerPreliminaryAnswer',
            'Формирование Финального ответа Плательщика': 'generatingPayerAnswer',
            'Финальный ответ плательщика сформирован': 'generatedPayerAnswer',
            'Подписание Финального ответа Плательщика': 'signingByPayer',
            'Финальный ответ Плательщика подписан': 'signedByPayer',
            'Предварительного ответ отправлен Плательщиком': 'payerPreliminaryAnswered',
            'Финальный ответ отправлен Плательщиком': 'payerAnswered'
        }
        self.map_account_type_codes_to_name = {
            '01': '01 - Базовая программа',
            '02': '02 - Счет по иногородним пациентам',
            '03': '03 - Счет по территориальной базовой программе',
            '04': '04 - Счёт по повторной идентификации (иногородние)',
            '05': '05 - Счёт по повторной идентификации (застрахованные)',
            '06': '06 - Счет по неидентифицированнным лицам',
            '07': '07 - Счет по авиамедицине - сверхбазовая программа',
            '08': '08 - Cчет СЭФД СМП по сверхбазовой програме психиатрических бригад'
        }

        db = QtGui.qApp.db
        table = db.table('Organisation')
        records = db.getRecordList(table,
                                  "smoCode, CONCAT(smoCode, ' | ', shortName) as title",
                                  "deleted = 0 and isInsurer = 1 and isActive = 1 and head_id is null and `area` like '23%'"
                                  )
        self.map_payer = {}
        for record in records:
            self.map_payer[forceString(record.value("smoCode"))] = forceString(record.value("title"))
        self.map_payer["unknown"] = "unknown | Не определен"

        self.modelAccounts.map_account_status_codes_to_name = self.map_account_status_codes_to_name
        self.modelAccounts.map_account_type_codes_to_name = self.map_account_type_codes_to_name

        self.cmbFilterEventType.setTable('EventType', False, filter=getWorkEventTypeFilter(isApplyActive=True))

        self.cmbServicesFrom.setTable('rbService', True, filter="SUBSTR(infis, 1, 1) IN ('A', 'B')", order='infis')
        self.cmbServicesTo.setTable('rbService', True, filter="SUBSTR(infis, 1, 1) IN ('A', 'B')", order='infis')
        self.cmbServicesFrom.setCurrentIndex(0)
        self.cmbServicesTo.setCurrentIndex(0)
        self.cmbServicesFrom.setShowFields(CRBComboBox.showCodeAndName)
        self.cmbServicesTo.setShowFields(CRBComboBox.showCodeAndName)

        self.event_mkb_filters = [self.chkFilterEventMKBPreliminary, self.chkFilterEventMKBConcomitant, self.edtFilterEventMKBFrom, self.edtFilterEventMKBTo]


    def setupPopupMenuAccounts(self):
        self.mnuAccounts = QtGui.QMenu(self)
        self.mnuAccounts.setObjectName('mnuAccounts')
        self.actAccountDetail = QtGui.QAction('Просмотреть детали счета', self)
        self.actAccountDetail.setObjectName('actAccountDetail')
        self.mnuAccounts.addAction(self.actAccountDetail)
        # self.mnuAccounts.addSeparator()
        self.tblAccounts.setPopupMenu(self.mnuAccounts)
        self.actAccountDetail.triggered.connect(self.on_actAccountDetail_triggered)

    def setupPopupMenuEvents(self):
        self.mnuEvents = QtGui.QMenu(self)
        self.mnuEvents.setObjectName('mnuEvents')
        self.actOpenEvent = QtGui.QAction('Открыть обращение', self)
        self.actOpenEvent.setObjectName('actOpenEvent')
        self.mnuEvents.addAction(self.actOpenEvent)
        self.tblEvents.setPopupMenu(self.mnuEvents)
        self.tblEvents.addPopupSeparator()
        self.tblEvents.addPopupCopyCell()
        self.actOpenEvent.triggered.connect(self.on_actOpenEvent_triggered)
        self.connect(self.tblEvents.popupMenu(), SIGNAL('aboutToShow()'), self.on_popupMenuEvents_aboutToShow)

    def setupPopupMenuSEFD(self):
        self.mnuSEFD = QtGui.QMenu(self)
        self.mnuSEFD.setObjectName('mnuSEFD')
        self.actSEFDCopyCurrentCell = QtGui.QAction('Копировать значение ячейки', self)
        self.actSEFDCopyCurrentCell.setObjectName('actSEFDCopyCurrentCell')
        self.mnuSEFD.addAction(self.actSEFDCopyCurrentCell)
        self.mnuSEFD.addSeparator()
        self.actSEFDCopyCurrentId = QtGui.QAction('Копировать идентификатор СЭФД', self)
        self.actSEFDCopyCurrentId.setObjectName('actSEFDCopyCurrentId')
        self.mnuSEFD.addAction(self.actSEFDCopyCurrentId)
        self.tblSEFD.setPopupMenu(self.mnuSEFD)
        self.actSEFDCopyCurrentCell.triggered.connect(self.on_actSEFDCopyCurrentCell_triggered)
        self.actSEFDCopyCurrentId.triggered.connect(self.on_actSEFDCopyCurrentId_triggered)

    def updateEventsList(self, posToId=None):
        self.modelEvents.clearCache()
        order = self.tblEvents.order() if self.tblEvents.order() else ['Event.setDate DESC', 'Event.id']
        db = QtGui.qApp.db
        table = db.table('Event')
        tableEventType = db.table('EventType')
        tableContract = db.table('Contract')
        tableFinance = db.table('rbFinance')
        tableEventTypePurpose = db.table('rbEventTypePurpose')

        queryTable = table
        queryTable = queryTable.innerJoin(tableEventType, tableEventType['id'].eq(table['eventType_id']))
        queryTable = queryTable.innerJoin(tableEventTypePurpose, tableEventTypePurpose['id'].eq(tableEventType['purpose_id']))
        queryTable = queryTable.innerJoin(tableContract, tableContract['id'].eq(table['contract_id']))
        queryTable = queryTable.innerJoin(tableFinance, tableFinance['id'].eq(tableContract['finance_id']))

        cond = [table['deleted'].eq(0),
                tableEventType['context'].notlike('relatedAction%'),
                table['execDate'].ge(self.edtEventDateFrom.date()),
                table['execDate'].lt(self.edtEventDateTo.date().addDays(1)),
                table['org_id'].eq(QtGui.qApp.currentOrgId()),
                table['expose'].eq(1),
                tableFinance['code'].eq(CFinanceType.CMI)
                ]

        if self.chkFilterEventType.isChecked() and self.cmbFilterEventType.value():
            cond.append(tableEventType['id'].inlist(self.cmbFilterEventType.value().split(', ')))

        if self.chkFilterEventId.isChecked() and self.edtFilterEventId.text():
            cond.append(table['id'].eq(self.edtFilterEventId.text()))

        if self.chkFilterEventOrgStructure.isChecked() and self.cmbFilterEventOrgStructure.value():
            tableExecPerson = db.table('Person')
            queryTable = queryTable.leftJoin(tableExecPerson, tableExecPerson['id'].eq(table['execPerson_id']))

            org_structure_id = self.cmbFilterEventOrgStructure.value()
            org_structure_id_list = db.getDescendants('OrgStructure', 'parent_id', org_structure_id)
            if org_structure_id_list:
                cond.append(tableExecPerson['orgStructure_id'].inlist(org_structure_id_list))

        if self.chkFilterEventPerson.isChecked():
            if self.cmbFilterEventPerson.value() == -1:
                cond.append(table['execPerson_id'].isNull())
            else:
                cond.append(table['execPerson_id'].eq(self.cmbFilterEventPerson.value()))

        if self.chkFilterEventDiagnosis.isChecked():
            mkb_from = MKBwithoutSubclassification(forceString(self.edtFilterEventMKBFrom.text()))
            mkb_to = MKBwithoutSubclassification(forceString(self.edtFilterEventMKBTo.text()))
            if mkb_from or mkb_to:
                if mkb_from and not mkb_to:
                    mkb_to = 'U'
                elif not mkb_from and mkb_to:
                    mkb_from = 'A'
                cond_type_mkb = ''
                if self.chkFilterEventMKBPreliminary.isChecked():
                    cond_type_mkb = ''' OR rbDiagnosisType.code = 7'''
                if self.chkFilterEventMKBConcomitant.isChecked() and not self.chkFilterEventMKBPreliminary.isChecked():
                    cond_type_mkb = ''' OR rbDiagnosisType.code = 9'''
                elif self.chkFilterEventMKBConcomitant.isChecked() and self.chkFilterEventMKBPreliminary.isChecked():
                    cond_type_mkb = ''' OR rbDiagnosisType.code = 11'''
                cond.append('''EXISTS(SELECT Diagnosis.id
            FROM Diagnosis INNER JOIN Diagnostic ON Diagnostic.diagnosis_id=Diagnosis.id
            INNER JOIN rbDiagnosisType ON Diagnostic.diagnosisType_id=rbDiagnosisType.id
            WHERE Diagnostic.event_id = Event.id AND Diagnosis.deleted = 0 AND Diagnostic.deleted = 0 %s %s
            AND (rbDiagnosisType.code = '1'
            OR (rbDiagnosisType.code = '2' AND Diagnostic.person_id = Event.execPerson_id
            AND (NOT EXISTS (SELECT DC.id FROM Diagnostic AS DC
            INNER JOIN rbDiagnosisType AS DT ON DT.id = DC.diagnosisType_id WHERE DT.code = '1'
            AND DC.event_id = Event.id
            LIMIT 1)))%s))''' % (('''AND Diagnosis.MKB >= '%s' ''' % mkb_from),
                                 ('''AND Diagnosis.MKB <= '%s' ''' % mkb_to), cond_type_mkb))

        if not self.rbtnShowAll.isChecked():
            tableEventExport = db.table('Event_Export')
            tableExternalSystem = db.table('rbExternalSystem')

            queryTable = queryTable.leftJoin(tableExternalSystem, tableExternalSystem['code'].eq('ФПУМП ГИС ОМС'))
            queryTable = queryTable.leftJoin(tableEventExport, db.joinAnd([tableEventExport['master_id'].eq(table['id']), tableExternalSystem['id'].eq(tableEventExport['system_id'])]))
            # queryTable = queryTable.leftJoin(tableExternalSystem, db.joinAnd([tableExternalSystem['id'].eq(tableEventExport['system_id']), tableExternalSystem['code'].eq('ФПУМП ГИС ОМС')]))

            if self.rbtnShowOnlyExportedEvents.isChecked():
                cond.append(db.joinAnd([tableEventExport['id'].isNotNull(), tableEventExport['externalId'].ne('')]))
            elif self.rbtnShowOnlyExportedWithErrorsEvents.isChecked():
                cond.append(db.joinAnd([tableEventExport['success'].eq(0), tableEventExport['externalId'].eq('')]))
            else:
                cond.append(db.joinOr([
                    tableEventExport['id'].isNull(),
                    db.joinAnd([tableEventExport['success'].eq(0), tableEventExport['externalId'].eq('')])
                ]))

        try:
            QtGui.QApplication.setOverrideCursor(QtGui.QCursor(Qt.WaitCursor))
            idList = db.getDistinctIdList(queryTable,
                                          table['id'].name(),
                                          cond,
                                          order)
            countEvent = len(idList)
            if len(idList) > 1000:
                idList = idList[:1000]

            self.tblEvents.setIdList(idList, posToId, countEvent)
            self.lblCountEvents.setText(u"Записей в списке: {0}".format(len(idList)))
        finally:
            QtGui.QApplication.restoreOverrideCursor()

    @pyqtSignature('QAbstractButton*')
    def on_buttonBoxEvents_clicked(self, button):
        buttonCode = self.buttonBoxEvents.standardButton(button)
        if buttonCode == QtGui.QDialogButtonBox.Apply:
            self.modelEvents.clearCache()
            self.updateEventsList(self.tblEvents.currentItemId())
        elif buttonCode == QtGui.QDialogButtonBox.Reset:
            self.on_buttonBoxEvents_reset()

    @pyqtSignature('QAbstractButton*')
    def on_buttonBoxAccounts_clicked(self, button):
        buttonCode = self.buttonBoxAccounts.standardButton(button)
        if buttonCode == QtGui.QDialogButtonBox.Apply:
            self.on_buttonBoxAccounts_apply()
        elif buttonCode == QtGui.QDialogButtonBox.Reset:
            self.on_buttonBoxAccounts_reset()

    def on_buttonBoxEvents_reset(self):
        self.rbtnShowAll.setChecked(True)
        self.chkFilterEventId.setChecked(False)
        currentDate = QDate.currentDate()
        self.edtEventDateFrom.setDate(firstMonthDay(currentDate))
        self.edtEventDateTo.setDate(currentDate)
        self.updateEventsList()

    @pyqtSignature('')
    def on_btnExportEvents_clicked(self):
        self.export_events()

    @pyqtSignature('')
    def on_btnExportSpecificEvents_clicked(self):
        event_id_list = self.tblEvents.selectedItemIdList()
        self.export_events(event_id_list)

    @pyqtSignature('')
    def on_btnGetFlkMekResult_clicked(self):
        if len(self.tblEvents.selectedItemIdList()) > 1:
            QtGui.QMessageBox.critical(self, 'Внимание!', 'Выберите только один случай!', QtGui.QMessageBox.Ok)
        elif not self.tblEvents.selectedItemIdList():
            QtGui.QMessageBox.critical(self, 'Внимание!', 'Выберите случай для получения данных!', QtGui.QMessageBox.Ok)
        else:
            event_id = self.tblEvents.currentItemId()
            self.get_flk_mek_result(event_id)

    @pyqtSignature('')
    def on_btnSEFDSearch_clicked(self):
        self.search_sefd()

    @pyqtSignature('')
    def on_btnExportSEFDEvents_clicked(self):
        db = QtGui.qApp.db
        selectedSEFDs = self.selectionModelInfoSEFD.selectedRows()
        if not selectedSEFDs:
            external_ids = [forceString(item[1]) for item in self.modelInfoSEFD.items]
        else:
            msgbox = QtGui.QMessageBox()
            msgbox.setIcon(QtGui.QMessageBox.Information)
            msgbox.setWindowFlags(msgbox.windowFlags() | Qt.WindowStaysOnTopHint)
            msgbox.setWindowTitle("Формирование счетов")
            msgbox.setText("Перевыгрузить сформированные СЭФД?")
            btn_all = QtGui.QPushButton()
            btn_all.setText('Все')
            btn_selected = QtGui.QPushButton()
            btn_selected.setText('Выбранные')

            msgbox.addButton(btn_all, QtGui.QMessageBox.ActionRole)
            msgbox.addButton(btn_selected, QtGui.QMessageBox.ActionRole)
            msgbox.addButton(QtGui.QMessageBox.Cancel)
            msgbox.exec_()
            if msgbox.clickedButton() == btn_all:
                external_ids = [forceString(item[1]) for item in self.modelInfoSEFD.items]
            elif msgbox.clickedButton() == btn_selected:
                external_ids = [forceString(self.modelInfoSEFD.items[index.row()][1]) for index in selectedSEFDs]
            else:
                return

        tableEventExport = db.table('Event_Export')
        tableExternalSystem = db.table('rbExternalSystem')
        queryTable = tableEventExport.leftJoin(tableExternalSystem, tableEventExport['system_id'].eq(tableExternalSystem['id']))
        cond = [
            tableExternalSystem['code'].eq('ФПУМП ГИС ОМС'),
            tableEventExport['externalId'].inlist(external_ids)
        ]
        event_ids = db.getDistinctIdList(queryTable, tableEventExport['master_id'].name(), cond, ['Event_Export.master_id'])
        self.export_events(event_ids)

    @pyqtSignature('')
    def on_btnGetForm_clicked(self):
        self.get_form()

    @pyqtSignature('')
    def on_btnGetFlkMekResultSEFD_clicked(self):
        self.get_flk_mek_result(None)

    def on_actSEFDCopyCurrentCell_triggered(self):
        index = self.tblSEFD.currentIndex()
        if index.isValid():
            carrier = QMimeData()
            data_as_text = self.tblSEFD.model().data(index, Qt.DisplayRole)
            carrier.setText(data_as_text.toString() if data_as_text else '')
            QtGui.qApp.clipboard().setMimeData(carrier)

    def on_actSEFDCopyCurrentId_triggered(self):
        index = self.tblSEFD.currentIndex()
        if index.isValid():
            index_for_sefd_id = self.tblSEFD.model().index(index.row(), 1)
            carrier = QMimeData()
            data_as_text = self.tblSEFD.model().data(index_for_sefd_id, Qt.DisplayRole)
            carrier.setText(data_as_text.toString() if data_as_text else '')
            QtGui.qApp.clipboard().setMimeData(carrier)

    def on_buttonBoxAccounts_apply(self):
        self.search_account()

    # @pyqtSignature('QModelIndex, QModelIndex')
    def on_selectionModelAccounts_currentRowChanged(self, current, previous):
        selected_rows = self.selectionModelAccounts.selectedRows()
        if selected_rows:
            accountItem = self.modelAccounts.items[selected_rows[0].row()]
            if int(accountItem[6]):
                self.search_account_patient(accountItem)
                self.search_account_unit(accountItem)
            else:
                self.modelAccountPatient.load_data([])
                self.modelAccountSEFD.load_data([])


    def on_actAccountDetail_triggered(self):
        accountItem = self.modelAccounts.items[self.selectionModelAccounts.selectedRows()[0].row()]
        self.account_detail(accountItem)

    @pyqtSignature('')
    def on_btnGenerate_clicked(self):
        selectedAccounts = self.selectionModelAccounts.selectedRows()
        if not selectedAccounts:
            self.generate_all_account()
        else:
            msgbox = QtGui.QMessageBox()
            msgbox.setIcon(QtGui.QMessageBox.Information)
            msgbox.setWindowFlags(msgbox.windowFlags() | Qt.WindowStaysOnTopHint)
            msgbox.setWindowTitle("Формирование счетов")
            msgbox.setText("Cформировать счета для выставления плательщику?")
            btn_all = QtGui.QPushButton()
            btn_all.setText('Все')
            btn_selected = QtGui.QPushButton()
            btn_selected.setText('Выбранные')

            msgbox.addButton(btn_all, QtGui.QMessageBox.ActionRole)
            msgbox.addButton(btn_selected, QtGui.QMessageBox.ActionRole)
            msgbox.addButton(QtGui.QMessageBox.Cancel)
            msgbox.exec_()
            if msgbox.clickedButton() == btn_all:
                self.generate_all_account()
            elif msgbox.clickedButton() == btn_selected:
                self.generate_selected_account(selectedAccounts)


    @pyqtSignature('')
    def on_btnSignPasport_clicked(self):
        self.get_account_passport_to_sign()

    @pyqtSignature('')
    def on_btnSignArchive_clicked(self):
        self.get_account_passport_archive_to_sign()

    @pyqtSignature('')
    def on_btnSendToPayer_clicked(self):
        selectedAccounts = self.selectionModelAccounts.selectedRows()
        if not selectedAccounts:
            self.send_all_account_for_payer()
        else:
            msgbox = QtGui.QMessageBox()
            msgbox.setIcon(QtGui.QMessageBox.Information)
            msgbox.setWindowFlags(msgbox.windowFlags() | Qt.WindowStaysOnTopHint)
            msgbox.setWindowTitle("Отправка счетов плательщику")
            msgbox.setText("Отправить счета плательщику?")
            btn_all = QtGui.QPushButton()
            btn_all.setText('Все')
            btn_selected = QtGui.QPushButton()
            btn_selected.setText('Выбранные')

            msgbox.addButton(btn_all, QtGui.QMessageBox.ActionRole)
            msgbox.addButton(btn_selected, QtGui.QMessageBox.ActionRole)
            msgbox.addButton(QtGui.QMessageBox.Cancel)
            msgbox.exec_()
            if msgbox.clickedButton() == btn_all:
                self.send_all_account_for_payer()
            elif msgbox.clickedButton() == btn_selected:
                self.send_package_account_for_payer(selectedAccounts)

    @pyqtSignature('')
    def on_btnGetAccountFile_clicked(self):
        if len(self.selectionModelAccounts.selectedRows()) > 1:
            QtGui.QMessageBox.critical(self, 'Внимание!', 'Выберите только один счёт!', QtGui.QMessageBox.Ok)
        elif not self.selectionModelAccounts.selectedRows():
            QtGui.QMessageBox.critical(self, 'Внимание!', 'Выберите счёт для получения ответа от плательщика!', QtGui.QMessageBox.Ok)
        else:
            account_id = self.modelAccounts.items[self.selectionModelAccounts.selectedRows()[0].row()][0]
            self.get_account_file(account_id)

    @pyqtSignature('bool')
    def on_chkFilterEventType_toggled(self, checked):
        self.cmbFilterEventType.setEnabled(checked)

    @pyqtSignature('bool')
    def on_chkFilterEventId_toggled(self, checked):
        self.edtFilterEventId.setEnabled(checked)

    @pyqtSignature('bool')
    def on_chkFilterEventOrgStructure_toggled(self, checked):
        self.cmbFilterEventOrgStructure.setEnabled(checked)
        if checked:
            self.cmbFilterEventPerson.setOrgStructureId(self.cmbFilterEventOrgStructure.value())
        else:
            self.cmbFilterEventPerson.setOrgStructureId(None)

    @pyqtSignature('bool')
    def on_chkFilterEventPerson_toggled(self, checked):
        self.cmbFilterEventPerson.setEnabled(checked)

    @pyqtSignature('bool')
    def on_chkFilterEventDiagnosis_toggled(self, checked):
        for mkb_filter in self.event_mkb_filters:
            mkb_filter.setEnabled(checked)

    @pyqtSignature('int')
    def on_cmbFilterSEFDOrgStructure_currentIndexChanged(self, index):
        org_structure_id = self.cmbFilterSEFDOrgStructure.value()
        if org_structure_id:
            self.cmbPerson.setOrgStructureId(org_structure_id)
        else:
            self.cmbPerson.setOrgStructureId(None)


    def on_popupMenuEvents_aboutToShow(self):
        self.actOpenEvent.setEnabled(bool(self.tblEvents.currentItem()))
        

    @pyqtSignature('')
    def on_actOpenEvent_triggered(self):
        self.openEvent()
        self.modelEvents.clearCache()
        self.updateEventsList(self.tblEvents.currentItemId())


    def openEvent(self):
        eventItem = self.tblEvents.currentItem()
        eventId = forceRef(eventItem.value('id'))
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
    
    def get_url_for_method(self, method):
        if not self.url:
            QtGui.QMessageBox.critical(self, 'Внимание!', 'Не указан IP адрес сервера сервиса!', QtGui.QMessageBox.Ok)
            return False, None
        
        # if not '/form/' in method:
        #     method = method + '?org_id={0}'.format(QtGui.qApp.currentOrgId())
        url = self.url.replace('\\\\', '//')
        url = urlparse.urljoin(url, '/api/personalized_accounting/{0}'.format(method).replace('//', '/'))
        return True, url
        

    def get_person_frmr_code(self, person_id):
        doctor_card = None
        reselect = False

        if not person_id:
            return doctor_card, reselect

        db = QtGui.qApp.db
        query = db.query(
            """SELECT COALESCE(v.code, pi.value) as doctorCardId 
               FROM Person_Identification pi
                 INNER JOIN rbAccountingSystem rbas on pi.system_id = rbas.id
                 LEFT JOIN `vPersonFRMRInfo` v ON v.id = pi.value_spr 
               WHERE pi.deleted = 0 
                 AND pi.master_id = %d
                 AND rbas.code = 'FRMR'
               ORDER BY pi.id DESC LIMIT 1""" % person_id)
        if query.next():
            doctor_card = forceString(query.value(0))
            if not doctor_card:
                reselect = True
        else:
            reselect = True

        if reselect:
            res = QtGui.QMessageBox.warning(self, 'Внимание!', 'Для указанного врача не найдена карточка в ФРМР! Перевыбрать врача или продолжить поиск без учёта врача?',
                                            QtGui.QMessageBox.Ok | QtGui.QMessageBox.Cancel,
                                            QtGui.QMessageBox.Cancel)
            if res == QtGui.QMessageBox.Cancel:
                reselect = False

        return doctor_card, reselect


    def get_org_structure_oid(self, org_structure_id):
        org_structure_oid = None
        reselect = False

        if not org_structure_id:
            return org_structure_oid, reselect

        db = QtGui.qApp.db
        query = db.query(
            """SELECT COALESCE(v.code, osi.value) as orgStructureOid 
               FROM OrgStructure_Identification osi
                 INNER JOIN rbAccountingSystem rbas on osi.system_id = rbas.id
                 LEFT JOIN `v1.2.643.5.1.13.13.99.2.114` v ON v.id = osi.value_spr 
               WHERE osi.deleted = 0 
                 AND osi.master_id = %d
                 AND rbas.urn = 'urn:oid:1.2.643.5.1.13.13.99.2.114'
               ORDER BY osi.id DESC LIMIT 1""" % org_structure_id)
        if query.next():
            org_structure_oid = forceString(query.value(0))
            if not org_structure_oid:
                reselect = True
        else:
            reselect = True

        if reselect:
            res = QtGui.QMessageBox.warning(self, 'Внимание!', 'Для указанного подразделения не найдена идентификация по справочнику 1.2.643.5.1.13.13.99.2.114!\nПеревыбрать подразделение или продолжить поиск без учёта подразделения?',
                                            QtGui.QMessageBox.Ok | QtGui.QMessageBox.Cancel,
                                            QtGui.QMessageBox.Cancel)
            if res == QtGui.QMessageBox.Cancel:
                reselect = False

        return org_structure_oid, reselect


    def export_events(self, event_id_list=[]):
        progressDialog = None
        if not event_id_list:
            event_id_list = self.modelEvents.idList()
            if not event_id_list:
                QtGui.QMessageBox.critical(self, 'Внимание!', 'Отсутствуют события для выгрузки!', QtGui.QMessageBox.Ok)
                return

        url_ok, url = self.get_url_for_method('/form/$export_specific_event')
        if not url_ok:
            return

        def stepIterator(progressDialog):
            for event_id in event_id_list:
                try:
                    resp = requests.get(url=url, params={'event_id': event_id})
                    if resp:
                        result = json.loads(resp.content)
                        if len(result['errors']):
                            message = 'Выгрузка произведена с ошибками: {0}'.format(result['errors'][0]['error'])
                            progressDialog.log(str(event_id), message)
                        elif len(result['success_events']):
                            data = result['success_events'][0]
                            message = 'Успешная выгрузка. Идентификатор в ФПУМП {0}, версия {1}'.format(data['id_fpump'], data['version_revision'])
                            progressDialog.log(str(event_id), message)
                        else:
                            progressDialog.log(str(event_id), 'При выгрузке произошла непредвиденная ошибка!')
                except Exception as e:
                    progressDialog.log('#%d' % event_id, exceptionToUnicode(e))
                    QtGui.qApp.logCurrentException()
                yield 1

        try:
            # progressDialog = CFormProgressDialog(self)
            progressDialog = CProgressWithLogDialog(self)
            # progressDialog.setNumContracts(1)
            progressDialog.setWindowTitle('Экспорт событий в ФПУМП')
            progressDialog.setFormat('%v из %m')
            progressDialog.setStepCount(len(event_id_list))
            progressDialog.setAutoStart(True)
            progressDialog.setAutoClose(False)
            progressDialog.setStepIterator(stepIterator)
            progressDialog.exec_()
        finally:
            QtGui.qApp.restoreOverrideCursor()
            if progressDialog:
                progressDialog.close()
                progressDialog.deleteLater()
            self.updateEventsList()


    def get_flk_mek_result(self, event_id):

        url_ok, url = self.get_url_for_method('/form/$get_event_flk_mek_result')
        if not url_ok:
            return

        try:
            if event_id:
                params = {'event_id': event_id}
            else:
                row = self.tblSEFD.currentRow()
                if row is None:
                    QtGui.QMessageBox.critical(self, 'Внимание!', 'Не выбран СЭФД!', QtGui.QMessageBox.Ok)
                    return

                row = self.modelInfoSEFD.items[row]
                event_type = 'O' if row[0] == 'АМБ' else 'I' if row[0] == 'СТЦ' else None
                if event_type is None:
                    QtGui.QMessageBox.critical(self, 'Внимание!', 'Не поддерживается работа с СМП!', QtGui.QMessageBox.Ok)
                    return
                params = {
                    'event_type': event_type,
                    'org_id': QtGui.qApp.currentOrgId(),
                    'id_fpump': row[1],
                    'version': row[2],
                    'recalculation_version': row[3]
                }
            resp = requests.get(url=url, params=params)
        except Exception as e:
            QtGui.QMessageBox.critical(self, 'Внимание!', 'Ошибка запроса данных о ФЛК и МЭК СЭФД.', QtGui.QMessageBox.Ok)
            return

        if resp:
            result = json.loads(resp.content)
            if result['success']:
                data = result['data']
                flk_mek_result = data.get('formFlkMekResult')
                if flk_mek_result:
                    account_flk_mek_result = flk_mek_result.get('accountFlkMekResult')
                    if account_flk_mek_result:
                        account_id = account_flk_mek_result.get('accountId')
                        account_version = account_id.get('accountVersionRevision')
                        account_type = account_id.get('accountType')
                        result_message = 'Идентификатор счёта: {0}\n'.format(account_id['accountId'])
                        result_message += 'Версия счёта: {0}\n'.format(account_version)
                        result_message += 'Тип счёта: {0}\n\n'.format(account_type)

                        flk_result = account_flk_mek_result.get('accountFlkResult', [])  # ассинхронные ФЛК счёта
                        if flk_result:
                            flk_result_falis = flk_result['fails'] if isinstance(flk_result['fails'], list) else [flk_result['fails']]
                            result_message += 'Ассинхронные ФЛК счёта:\n'
                            result_message += '\n'.join(['• ' + fail['ruleCode'] + ' | ' + fail['ruleMessage'] for fail in flk_result_falis]) + '\n\n'

                        mek_result = account_flk_mek_result.get('formAccountMekResult', [])  # результаты МЭК счёта
                        if mek_result:
                            mek_result_falis = mek_result['fails'] if isinstance(mek_result['fails'], list) else [mek_result['fails']]
                            result_message += 'Результаты МЭК счёта:\n'
                            result_message += '\n'.join(['• ' + fail['ruleCode'] + ' | ' + fail['ruleMessage'] for fail in mek_result_falis]) + '\n\n'

                        flk_creation_result = account_flk_mek_result.get('creationAccountFlkResult', [])  # результаты ФЛК создания счёта
                        if flk_creation_result:
                            flk_creation_falis = flk_creation_result['fails'] if isinstance(flk_creation_result['fails'], list) else [flk_creation_result['fails']]
                            result_message += 'Результаты ФЛК создания счёта:\n'
                            result_message += '\n'.join(['• ' + fail['ruleCode'] + ' | ' + fail['ruleMessage'] for fail in flk_creation_falis])

                        QtGui.QMessageBox.information(self, 'Данные о ФЛК и МЭК', result_message.rstrip('\n\n'))
                    else:
                        QtGui.QMessageBox.information(self, 'Данные о ФЛК и МЭК', 'Не было найдено информации о ФЛК и МЭК по случаю!')
                else:
                    QtGui.QMessageBox.information(self, 'Данные о ФЛК и МЭК', 'Не было найдено информации о ФЛК и МЭК по случаю!')
            else:
                QtGui.QMessageBox.critical(self, 'Внимание!', 'Ошибка запроса данных о ФЛК и МЭК СЭФД:\n{0}'.format(result.get('note', result.get('error', ''))), QtGui.QMessageBox.Ok)
        else:
            QtGui.QMessageBox.critical(self, 'Внимание!', 'Ошибка запроса данных о ФЛК и МЭК СЭФД.', QtGui.QMessageBox.Ok)


    def search_sefd(self):
        result_items = []
        search_filters = {}
        
        url_ok, url = self.get_url_for_method('/pmd_grid/$search')
        if not url_ok:
            return

        pmd_id = forceString(self.edtSEFDIdentificator.text())
        if pmd_id:
            search_filters = {
                'pmdId': pmd_id,
                'page': 1,
                'limit': 100
            }
        else:
            org_structure_oid, reselect = self.get_org_structure_oid(self.cmbFilterSEFDOrgStructure.value())
            if reselect:
                return
            elif org_structure_oid:
                search_filters['medicalOrganizationDepartmentCode'] = org_structure_oid

            doctor_card, reselect = self.get_person_frmr_code(self.cmbPerson.value())
            if reselect:
                return
            elif doctor_card:
                search_filters['doctorCode'] = doctor_card

            if self.cmbServicesFrom.value() or self.cmbServicesTo.value():
                search_filters['medicalServiceCodeRange'] = {}
                if self.cmbServicesFrom.value():
                    search_filters['medicalServiceCodeRange']['medicalCodeRangeFrom'] = forceString(self.cmbServicesFrom.code())
                if self.cmbServicesTo.value():
                    search_filters['medicalServiceCodeRange']['medicalCodeRangeTo'] = forceString(self.cmbServicesTo.code())

            if self.cmbMKB.text():
                search_filters['diagnosisCodes'] = forceString(self.cmbMKB.text()).split(',')

            if not self.rbtnAllTypes.isChecked():
                search_filters['pmdTypeCode'] = 1 if self.rbtnSTCType.isChecked() else 2

            search_filters['page'] = 1
            search_filters['limit'] = 100

            pmd_status_code = self.map_status_names_to_codes.get(forceString(self.cmbPmdStatus.currentText()))
            if pmd_status_code:
                search_filters['pmdStatus'] = pmd_status_code

            search_filters['caseCompleted'] = {
                'dateFrom': self.edtCaseCompletedDateFrom.date().toPyDate().strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3],
                'dateTo': self.edtCaseCompletedDateTo.date().toPyDate().strftime("%Y-%m-%dT23:59:59.%f")[:-3]
            }

        has_more = True
        QtGui.QApplication.setOverrideCursor(QtGui.QCursor(Qt.WaitCursor))
        while has_more:
            try:
                resp = requests.post(url=url, params={'org_id': QtGui.qApp.currentOrgId()}, json=json.loads(json.dumps(search_filters)))
            except Exception as e:
                QtGui.QMessageBox.critical(self, 'Внимание!', 'Ошибка запроса СЭФД', QtGui.QMessageBox.Ok)
                QtGui.QApplication.restoreOverrideCursor()
                return
            if resp:
                result = json.loads(resp.content)
                if result['success']:
                    data = result['data']
                    meta = data['Envelope']['Body']['pmdSearchResponse']['meta']
                    total_items = int(meta['totalItems'])
                    has_more = True if meta['hasMore'] == 'true' else False
                    if total_items:
                        search_filters['page'] += 1
                        items = data['Envelope']['Body']['pmdSearchResponse']['items']['item']
                        if isinstance(items, dict):
                            items = [items]
                        for response_item in items:
                            pmd_type = response_item['pmdId'].get('pmdType', None)
                            patient = response_item['patient']
                            patient_full_name = patient['fullName'] if patient else None
                            result_items.append([
                                'АМБ' if pmd_type == 'amb' else 'СТЦ' if pmd_type == 'stc' else 'СМП' if pmd_type == 'smp' else None,
                                int(response_item['pmdId']['pmdId']),
                                int(response_item['pmdId']['pmdVersionRevision']),
                                int(response_item['pmdId'].get('pmdRecalculationVersion', 0)),
                                patient_full_name,
                                response_item.get('tfoms', None),
                                QDateTime.fromString(response_item['medicalEventEndingDate'], Qt.ISODate),
                                response_item['diagnosis'],
                                response_item.get('medicalKSG', None),
                                response_item.get('medicalService', None),
                                float(response_item.get('medicalServiceTotalSum', 0)) / 100,
                                response_item.get('medicalOrganization', None),
                                response_item.get('medicalOrganizationDepartment', None),
                                response_item.get('pmdFlkResultSum', None),
                                response_item.get('accountFlkResultSum', None),
                                response_item.get('pmdStatus', None)
                            ])
            else:
                QtGui.QApplication.restoreOverrideCursor()
                QtGui.QMessageBox.critical(self, 'Внимание!', 'Ошибка запроса СЭФД', QtGui.QMessageBox.Ok)
                has_more = False

        self.modelInfoSEFD.load_data(result_items)
        self.lblCountSEFD.setText(u"Записей в списке: {0}".format(len(result_items)))
        QtGui.QApplication.restoreOverrideCursor()


    def get_form(self):

        url_ok, url = self.get_url_for_method('/form/$get_form')
        if not url_ok:
            return

        row = self.tblSEFD.currentRow()
        if row is None:
            QtGui.QMessageBox.critical(self, 'Внимание!', 'Не выбран СЭФД!', QtGui.QMessageBox.Ok)
            return

        row = self.modelInfoSEFD.items[row]
        type_form = 'amb' if row[0] == 'АМБ' else 'stc' if row[0] == 'СТЦ' else None
        try:
            resp = requests.get(url=url, params={'id_fpump': row[1], 'type_form': type_form, 'org_id': QtGui.qApp.currentOrgId()})
        except Exception as e:
            QtGui.QMessageBox.critical(self, 'Внимание!', 'Ошибка запроса СЭФД', QtGui.QMessageBox.Ok)
            return
        if resp:
            result = json.loads(resp.content)
            if result['success']:

                data = result['data']
                meta = result.get('meta')
                form_flk_result = result.get('form_flk_result')
                calculation_flk_result = result.get('calculation_flk_result')
                enrichment_error_result = result.get('enrichment_error_result')
                note = 'Идентификатор СЭФД: {0}.'.format(meta['id']['pmdId'])
                note = note + '\nТип документа: {0}.'.format(row[0])
                note = note + '\nВерсия документа: {0}.'.format(meta['id']['pmdVersionRevision'])
                status = meta['pmdStatus'] + ' | ' + self.modelInfoSEFD.map_status_codes_to_names.get(meta['pmdStatus'], '')
                prev_status = meta['prevPmdStatus'] + ' | ' + self.modelInfoSEFD.map_status_codes_to_names.get(meta['prevPmdStatus'], '')
                note = note + '\nСтатус документа: {0}.'.format(status)
                note = note + '\nПредыдущий статус документа: {0}.'.format(prev_status)

                if form_flk_result:
                    form_flk_fails = form_flk_result['fails'] if isinstance(form_flk_result['fails'], list) else [form_flk_result['fails']]
                    note += '\n\nОшибки ФЛК:\n'
                    note += '\n'.join(['• ' + fail['ruleCode'] + ' | ' + fail['ruleMessage'] for fail in form_flk_fails])

                if calculation_flk_result:
                    calc_flk_fails = calculation_flk_result['fails'] if isinstance(calculation_flk_result['fails'], list) else [calculation_flk_result['fails']]
                    note += '\n\nОшибки расчёта СЭФД:\n'
                    note += '\n'.join(['• ' + fail['ruleCode'] + ' | ' + fail['ruleMessage'] for fail in calc_flk_fails])

                if enrichment_error_result:
                    enrichment_errors = enrichment_error_result['fails'] if isinstance(enrichment_error_result['fails'], list) else [enrichment_error_result['fails']]
                    note += '\n\nПрочие ошибки:\n'
                    note += '\n'.join(['• ' + fail['ruleCode'] + ' | ' + fail['ruleMessage'] for fail in enrichment_errors])

                widget = QtGui.qApp.activeModalWidget()
                buttons = QtGui.QMessageBox.Ok
                msg_box = QtGui.QMessageBox(widget)
                msg_box.setIcon(QtGui.QMessageBox.Information)
                msg_box.setWindowTitle('Внимание!')
                msg_box.addButton(buttons)
                msg_box.setDefaultButton(QtGui.QMessageBox.Ok)
                msg_box.setText(note)
                msg_box.setDetailedText(data)
                # msg_box.setSizePolicy(QtGui.QSizePolicy.Expanding, QtGui.QSizePolicy.Expanding)
                # msg_box.setStyleSheet("QLabel{min-width: 200px;min-height: 300px;}")
                msg_box.show()
            else:
                QtGui.QMessageBox.critical(self, 'Внимание!', 'Ошибка запроса СЭФД:\n{0}'.format(result['note']), QtGui.QMessageBox.Ok)
        else:
            QtGui.QMessageBox.critical(self, 'Внимание!', 'Ошибка запроса СЭФД', QtGui.QMessageBox.Ok)


    def search_account(self):
        items = []

        url_ok, url = self.get_url_for_method('/account_grid/$search_account_for_mo_extended')
        if not url_ok:
            return

        params = {}
        params['page'] = 1
        params['limit'] = 100
        params['reportPeriod'] = {}
        params['reportPeriod']['dateFrom'] = self.edtDateFrom.date().toPyDate().strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] # "2026-08-01T00:00:00.000+03:00"
        params['reportPeriod']['dateTo'] = self.edtDateTo.date().toPyDate().strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] #"2026-08-31T00:00:00.000+03:00"
        payer = self.cmbPayer.value()
        if payer:
            params['payerCode'] = self.cmbPayer.text().split('|')[0].rstrip()
        status = self.cmbState.currentIndex()
        if status:
            params['accountState'] = [self.map_account_status_names_to_code.get(forceString(self.cmbState.currentText()))]

        has_more = True
        while has_more:
            try:
                resp = requests.post(url=url, params={'org_id': QtGui.qApp.currentOrgId()}, json=json.loads(json.dumps(params)))
            except Exception:
                QtGui.QMessageBox.critical(self, 'Внимание!', 'Ошибка запроса списка реестров', QtGui.QMessageBox.Ok)
                return
            if resp:
                result = json.loads(resp.content)
                if result['success']:
                    data = result['data']
                    meta = data['Envelope']['Body']['searchAccountForMoExtendedResponse']['meta']
                    total_items = int(meta['totalItems'])
                    has_more = True if meta['hasMore'] == 'true' else False
                    if total_items:
                        params['page'] += 1
                        response_items = data['Envelope']['Body']['searchAccountForMoExtendedResponse']['items']['item']
                        if isinstance(response_items, dict):
                            response_items = [response_items]
                        for response_item in response_items:
                            # ['Идентификатор', 'Тип счета', 'Статус', 'Версия', 'Плательщик', 'Кол-во пациентов', 'Кол-во случаев', 'Кол-во услуг', 'Заявленная сумма', 'Сумма по паспорту']
                            items.append([response_item['accountInfo']['accountId']['accountId'],
                                          response_item['accountInfo']['accountId']['accountType'],
                                          response_item['accountInfo']['accountState'],
                                          response_item['accountInfo']['accountId']['accountVersionRevision'],
                                          self.map_payer.get(response_item['payerCode'], response_item['payerCode']),
                                          response_item.get('patientCount'),
                                          response_item.get('pmdCount'),
                                          response_item.get('servicesCount'),
                                          '{:.2f}'.format(Decimal(response_item.get('declaredAccountCost')) / 100),
                                          '{:.2f}'.format(Decimal(response_item.get('accountCostByPassport')) / 100)])
            else:
                QtGui.QMessageBox.critical(self, 'Внимание!', 'Ошибка запроса списка реестров', QtGui.QMessageBox.Ok)
                has_more = False

        self.modelAccounts.load_data(items)

    def search_account_patient(self, accountItem):
        items = []

        url_ok, url = self.get_url_for_method('/account_grid/$search_account_patient_for_mo')
        if not url_ok:
            return

        params = {}
        params['page'] = 1
        params['limit'] = 100
        params['accountId'] = accountItem[0] #"a92af122-7921-416b-8370-81a354cd0fbf"
        params['accountVersionRevision'] = accountItem[3]
        params['accountType'] = accountItem[1] #"ErrorAccount"

        try:
            resp = requests.post(url=url, params={'org_id': QtGui.qApp.currentOrgId()}, json=json.loads(json.dumps(params)))
        except Exception as e:
            QtGui.QMessageBox.critical(self, 'Внимание!', 'Ошибка запроса списка пациентов', QtGui.QMessageBox.Ok)
            return

        if resp:
            result = json.loads(resp.content)
            if result['success']:
                data = json.loads(result['data'])
                total_items = int(data['Envelope']['Body']['searchAccountPatientForMoResponse']['patientSearchResponse']['meta']['totalItems'])
                if total_items:
                    if total_items > 1:
                        for json_item in data['Envelope']['Body']['searchAccountPatientForMoResponse']['patientSearchResponse']['items']:
                            items.append([json_item])
                    else:
                        items = [[data['Envelope']['Body']['searchAccountPatientForMoResponse']['patientSearchResponse']['items']]]
        else:
            QtGui.QMessageBox.critical(self, 'Внимание!', 'Ошибка запроса списка пациентов', QtGui.QMessageBox.Ok)

        self.modelAccountPatient.load_data(items)

    def search_account_unit(self, accountItem):
        
        items = []

        url_ok, url = self.get_url_for_method('/account_grid/$search_account_unit_for_mo_extended')
        if not url_ok:
            return

        params = {}
        params['accountId'] = {}
        params['accountId']['accountId'] = accountItem[0]
        params['accountId']['accountVersionRevision'] = accountItem[3]
        params['page'] = 1
        params['limit'] = 100

        has_more = True
        while has_more:
            try:
                resp = requests.post(url=url, params={'org_id': QtGui.qApp.currentOrgId()}, json=json.loads(json.dumps(params)))
            except Exception:
                QtGui.QMessageBox.critical(self, 'Внимание!', 'Ошибка запроса списка реестров', QtGui.QMessageBox.Ok)
                return

            if resp:
                result = json.loads(resp.content)
                if result['success']:
                    data = result['data']
                    meta = data['Envelope']['Body']['searchAccountUnitForMoExtendedResponse']['meta']
                    total_items = int(meta['totalItems'])
                    has_more = True if meta['hasMore'] == 'true' else False
                    if total_items:
                        params['page'] += 1
                        response_items = data['Envelope']['Body']['searchAccountUnitForMoExtendedResponse']['items']['item']
                        if isinstance(response_items, dict):
                            response_items = [response_items]
                        items.extend(response_items)
                        # if total_items > 1:
                        #     items = data['Envelope']['Body']['searchAccountUnitForMoExtendedResponse']['items']['item']
                        # else:
                        #     items = [data['Envelope']['Body']['searchAccountUnitForMoExtendedResponse']['items']['item']]
            else:
                QtGui.QMessageBox.critical(self, 'Внимание!', 'Ошибка запроса списка СЭФД', QtGui.QMessageBox.Ok)
                has_more = False

        self.modelAccountSEFD.load_data(items)

    def account_detail(self, accountItem):
        
        data = {}

        url_ok, url = self.get_url_for_method('/account_grid/$account_detail_mo_extended')
        if not url_ok:
            return

        params = {}
        params['accountId'] = accountItem[0]
        params['accountVersionRevision'] = accountItem[3]

        try:
            resp = requests.post(url=url, params={'org_id': QtGui.qApp.currentOrgId()}, json=json.loads(json.dumps(params)))
        except Exception as e:
            QtGui.QMessageBox.critical(self, 'Внимание!', 'Ошибка запроса списка пациентов', QtGui.QMessageBox.Ok)
            return

        if resp:
            result = json.loads(resp.content)
            if result['success']:
                note = ''
                data = result['data']
                account_detail = data['Envelope']['Body']['accountDetailMoExtendedResponse']
                account_info = account_detail['accountInfo']
                account_id = account_info['accountId']
                note += 'Идентификатор счёта: {0}\n'.format(account_id['accountId'])
                note += 'Версия счёта: {0}\n'.format(account_id['accountVersionRevision'])
                note += 'Тип счёта: {0} | {1}\n'.format(self.map_account_type_codes_to_name.get(account_id['accountType'], 'Не определено'), account_info.get('accountTypeTitle', ''))
                note += 'Статус счёта: {0}\n'.format(self.map_account_status_codes_to_name.get(account_info['accountState'], 'Не определено'))
                if account_info.get('accountPreviousState'):
                    note += 'Предыдущий статус счёта: {0}\n'.format(self.map_account_status_codes_to_name.get(account_info['accountPreviousState'], 'Не определено'))
                if account_info.get('errorDescription'):
                    pass
                if account_detail.get('patientCount'):
                    note += 'Количество пациентов в счёте: {0}\n'.format(account_detail['patientCount'])
                if account_detail.get('pmdCount'):
                    note += 'Количество законченных случаев в счёте: {0}\n'.format(account_detail['pmdCount'])
                if account_detail.get('servicesCount'):
                    note += 'Количество рассчитанных услуг в счёте: {0}\n'.format(account_detail['servicesCount'])
                note += 'Заявленная сумма счёта, рублей: {0}\n'.format(forceString(float(account_detail['declaredAccountCost']) / 100))
                note += 'Сумма по паспорту счёта, рублей: {0}\n'.format(forceString(float(account_detail['accountCostByPassport']) / 100))

                QtGui.QMessageBox.information(self, 'Детали счёта', note.rstrip('\n'))
        else:
            QtGui.QMessageBox.critical(self, 'Внимание!', 'Ошибка запроса списка пациентов', QtGui.QMessageBox.Ok)

        # msgbox = QtGui.QMessageBox()
        # msgbox.setIcon(QtGui.QMessageBox.Information)
        # msgbox.setWindowFlags(msgbox.windowFlags() | Qt.WindowStaysOnTopHint)
        # msgbox.setWindowTitle("Детали счета")
        # msgbox.setText(note)
        # msgbox.addButton(QtGui.QMessageBox.Ok)
        # return msgbox.exec_()

    def generate_all_account(self):
        msg_text = ''

        url_ok, url = self.get_url_for_method('/account_command/$generate_all_account_for_payer')
        if not url_ok:
            return

        params = {}
        params['reportPeriod'] = firstMonthDay(self.edtDateFrom.date()).toPyDate().strftime("%Y-%m-%d")

        try:
            resp = requests.post(url=url, params={'org_id': QtGui.qApp.currentOrgId()}, json=json.loads(json.dumps(params)))
        except Exception as e:
            QtGui.QMessageBox.critical(self, 'Внимание!', 'Ошибка запроса формирования счетов', QtGui.QMessageBox.Ok)
            return

        if resp:
            result = json.loads(resp.content)
            if result['success']:
                data = result['data']
                status = data['Envelope']['Body']['generateAllAccountForPayerResponse'].get('status')
                account_list = data['Envelope']['Body']['generateAllAccountForPayerResponse'].get('accountList')
                account = data['Envelope']['Body']['generateAllAccountForPayerResponse'].get('account')
                msg_text = 'Запрос на формирование счетов был успешно отправлен!\nСтатус: {0}.'.format(status['code'])
                if status.get('message'):
                    msg_text += '\nДополнительная информация: {0}'.format(status['message'])
                if account:
                    status_change_error = account.get('statusChangeError')
                    if status_change_error:
                        msg_text += '\nВозникшие ошибки:\n{0}'.format(status_change_error['errorCode'] + ' | ' + status_change_error['userMessage'])
                self.search_account()  # обновить таблицу для отображения актуальной информации
            else:
                msg_text = result['note']
                # total_items = int(data['Envelope']['Body']['searchAccountPatientForMoResponse']['patientSearchResponse']['meta']['totalItems'])
                # if total_items:
                #     if total_items > 1:
                #         for json_item in data['Envelope']['Body']['searchAccountPatientForMoResponse']['patientSearchResponse']['items']:
                #             items.append([json_item])
                #     else:
                #         items = [[data['Envelope']['Body']['searchAccountPatientForMoResponse']['patientSearchResponse']['items']]]
        else:
            QtGui.QMessageBox.critical(self, 'Внимание!', 'Ошибка запроса формирования счетов', QtGui.QMessageBox.Ok)

        msgbox = QtGui.QMessageBox()
        msgbox.setIcon(QtGui.QMessageBox.Information)
        msgbox.setWindowFlags(msgbox.windowFlags() | Qt.WindowStaysOnTopHint)
        msgbox.setWindowTitle("Формирование счетов")
        msgbox.setText(msg_text)
        msgbox.addButton(QtGui.QMessageBox.Ok)
        return msgbox.exec_()

    def generate_selected_account(self, accounts):
        msg_text = ''

        url_ok, url = self.get_url_for_method('/account_command/$generate_package_account_for_payer')
        if not url_ok:
            return

        params = {}
        params['items'] = []
        for accountIndex in accounts:
            accountItem = self.modelAccounts.items[accountIndex.row()]
            params['items'].append(accountItem[0])
        params['isSendingByPackage'] = bool(len(accounts) > 1)

        try:
            resp = requests.post(url=url, params={'org_id': QtGui.qApp.currentOrgId()}, json=json.loads(json.dumps(params)))
        except Exception as e:
            QtGui.QMessageBox.critical(self, 'Внимание!', 'Ошибка запроса формирования выбранных счетов', QtGui.QMessageBox.Ok)
            return

        if resp:
            result = json.loads(resp.content)
            if result['success']:
                data = result['data']
                status = data['Envelope']['Body']['generatePackageAccountForPayerResponse'].get('status')
                account_list = data['Envelope']['Body']['generatePackageAccountForPayerResponse'].get('accountList')
                account = data['Envelope']['Body']['generatePackageAccountForPayerResponse'].get('account')
                msg_text = 'Запрос на формирование счетов был успешно отправлен!\nСтатус: {0}.'.format(status['code'])
                if status.get('message'):
                    msg_text += '\nДополнительная информация: {0}'.format(status['message'])
                if account:
                    status_change_error = account.get('statusChangeError')
                    if status_change_error:
                        msg_text += '\nВозникшие ошибки:\n{0}'.format(status_change_error['errorCode'] + ' | ' + status_change_error['userMessage'])
                # msg_text = result['data']
                self.search_account()  # обновить таблицу для отображения актуальной информации
            else:
                msg_text = result['note']
        else:
            QtGui.QMessageBox.critical(self, 'Внимание!', 'Ошибка запроса формирования выбранных счетов', QtGui.QMessageBox.Ok)

        msgbox = QtGui.QMessageBox()
        msgbox.setIcon(QtGui.QMessageBox.Information)
        msgbox.setWindowFlags(msgbox.windowFlags() | Qt.WindowStaysOnTopHint)
        msgbox.setWindowTitle("Формирование выбранных счетов")
        msgbox.setText(msg_text)
        msgbox.addButton(QtGui.QMessageBox.Ok)
        return msgbox.exec_()

    def get_account_passport_to_sign(self):
        file_name = ''
        data = {}

        url_ok, url = self.get_url_for_method('/account_command/$get_account_passport_to_sign')
        if not url_ok:
            return

        accountItem = self.modelAccounts.items[self.selectionModelAccounts.selectedRows()[0].row()]
        params = {}
        params['accountId'] = accountItem[0]
        params['accountVersionRevision'] = accountItem[3]

        api = MSCApi(QtGui.qApp.getCsp())
        certUser = QtGui.qApp.getUserCert(api)

        params['certificate'] = certUser.sha1().encode('hex').lower()
        params['owner'] = certUser.commonName()
        params['validityPeriodFrom'] = certUser.notBefore().strftime("%Y-%m-%d")
        params['validityPeriodTo'] = certUser.notAfter().strftime("%Y-%m-%d")
        orgTitle = certUser.org()
        if orgTitle:
            params['owner'] = certUser.org()

        try:
            resp = requests.post(url=url, params={'org_id': QtGui.qApp.currentOrgId()}, json=json.loads(json.dumps(params)))
        except Exception as e:
            QtGui.QMessageBox.critical(self, 'Внимание!', 'Ошибка запроса подписания паспорта счета', QtGui.QMessageBox.Ok)
            return

        if resp:
            result = json.loads(resp.content)
            if result['success']:
                file_name = result['data']['fileNamePdf']
                binary_data = base64.b64decode(result['data']['fileBodyPdf'])

                signature = certUser.createDetachedSignature(binary_data)
                fileSignature = base64.b64encode(signature)
                path_to_passport = self.save_retrieved_data(file_name, binary_data)

                wizard = CExportWizard(self, 'passport')
                # wizard.set_file(binary_data)
                wizard.set_file_name(file_name)
                wizard.set_file_path(path_to_passport)
                wizard.set_account_id(accountItem[0])
                wizard.set_account_version(accountItem[3])
                wizard.set_signature(signature, fileSignature)
                wizard.exec_()
            else:
                QtGui.QMessageBox.critical(self, 'Ошибка запроса на получение паспорта счёта!', result['note'], QtGui.QMessageBox.Ok)
                # self.submit_account_passport_signature(accountItem[0], accountItem[3], fileSignature, file_name)
        else:
            QtGui.QMessageBox.critical(self, 'Внимание!', 'Ошибка запроса подписания паспорта счета', QtGui.QMessageBox.Ok)

        # msgbox = QtGui.QMessageBox()
        # msgbox.setIcon(QtGui.QMessageBox.Information)
        # msgbox.setWindowFlags(msgbox.windowFlags() | Qt.WindowStaysOnTopHint)
        # msgbox.setWindowTitle("Подписание паспорта счета")
        # msgbox.setText('Получен и подписан паспорт счета {0}'.format(file_name))
        # msgbox.addButton(QtGui.QMessageBox.Ok)
        # return msgbox.exec_()

    def submit_account_passport_signature(self, accountId, accountVersionRevision, fileSignature, fileNamePdf, wizard):

        url_ok, url = self.get_url_for_method('/account_command/$submit_account_passport_signature')
        if not url_ok:
            return

        params = {}
        params['accountId'] = accountId
        params['accountVersionRevision'] = accountVersionRevision
        params['fileSignature'] = fileSignature
        params['fileNamePdf'] = fileNamePdf
        result = ''

        try:
            resp = requests.post(url=url, params={'org_id': QtGui.qApp.currentOrgId()}, json=json.loads(json.dumps(params)))
        except Exception as e:
            wizard.page2 = CExportPageSaveFile(wizard)
            # wizard.page2.setSubTitle('Внимание!')
            wizard.page2.lblDir.setText('Ошибка отправки подписанного паспорта счета!')
            wizard.page2.edtDir.setVisible(False)
            wizard.page2.btnSelectDir.setVisible(False)
            wizard.addPage(wizard.page2)
            wizard.setPage(1)
            # QtGui.QMessageBox.critical(self, 'Внимание!', 'Ошибка отправки подписанного паспорта счета', QtGui.QMessageBox.Ok)
            # return

        if not resp:
            wizard.page2 = CExportPageSaveFile(wizard)
            # wizard.page2.setSubTitle('Внимание!')
            wizard.page2.lblDir.setText('Ошибка отправки подписанного паспорта счета!')
            wizard.page2.edtDir.setVisible(False)
            wizard.page2.btnSelectDir.setVisible(False)
            wizard.addPage(wizard.page2)
            wizard.setPage(1)
            # QtGui.QMessageBox.critical(self, 'Внимание!', 'Ошибка отправки подписанного паспорта счета', QtGui.QMessageBox.Ok)

        # msgbox = QtGui.QMessageBox()
        # msgbox.setIcon(QtGui.QMessageBox.Information)
        # msgbox.setWindowFlags(msgbox.windowFlags() | Qt.WindowStaysOnTopHint)
        # msgbox.setWindowTitle("Отправка подписанного паспорта счета")
        # msgbox.setText(result)
        # msgbox.addButton(QtGui.QMessageBox.Ok)
        # return msgbox.exec_()
        wizard.page2 = CExportPageSaveFile(wizard)
        # wizard.page2.setSubTitle('Успех!')
        wizard.page2.lblDir.setText('Паспорт счёта был успешно подписан и отправлен!')
        wizard.page2.edtDir.setVisible(False)
        wizard.page2.btnSelectDir.setVisible(False)
        wizard.addPage(wizard.page2)
        wizard.removePage(wizard.currentId())
        self.search_account()  # обновить таблицу для отображения актуальной информации
        # wizard.setPage(1)

    def get_account_passport_archive_to_sign(self):
        
        data = {}

        if not self.selectionModelAccounts.selectedRows():
            QtGui.QMessageBox.critical(self, 'Внимание!', 'Выберите счёт!', QtGui.QMessageBox.Ok)
            return

        url_ok, url = self.get_url_for_method('/account_command/$get_account_passport_archive_to_sign')
        if not url_ok:
            return

        accountItem = self.modelAccounts.items[self.selectionModelAccounts.selectedRows()[0].row()]
        params = {}
        params['accountId'] = accountItem[0]
        params['accountVersionRevision'] = accountItem[3]

        try:
            resp = requests.post(url=url, params={'org_id': QtGui.qApp.currentOrgId()}, json=json.loads(json.dumps(params)))
        except Exception as e:
            QtGui.QMessageBox.critical(self, 'Внимание!', 'Ошибка запроса подписания архива счета', QtGui.QMessageBox.Ok)
            return

        if resp:
            result = json.loads(resp.content)
            if result['success']:
                binary_data = base64.b64decode(result['data']['fileBodyArchive'])
                file_name = result['data']['fileNameArchive']
                api = MSCApi(QtGui.qApp.getCsp())
                certUser = QtGui.qApp.getUserCert(api)
                fileSignature = base64.b64encode(certUser.createDetachedSignature(binary_data))
                path_to_archive = self.save_retrieved_data(file_name, binary_data)

                wizard = CExportWizard(self, 'archiveSign')
                # wizard.set_file(binary_data)
                wizard.set_file_name(file_name)
                wizard.set_file_path(path_to_archive)
                wizard.set_account_id(accountItem[0])
                wizard.set_account_version(accountItem[3])
                wizard.set_signature(None, fileSignature)
                wizard.exec_()
                # self.submit_account_passport_archive_signature(accountItem[0], accountItem[3], fileSignature, result['data']['fileNameArchive'])
        else:
            QtGui.QMessageBox.critical(self, 'Внимание!', 'Ошибка запроса подписания архива счета', QtGui.QMessageBox.Ok)

        # msgbox = QtGui.QMessageBox()
        # msgbox.setIcon(QtGui.QMessageBox.Information)
        # msgbox.setWindowFlags(msgbox.windowFlags() | Qt.WindowStaysOnTopHint)
        # msgbox.setWindowTitle("Подписание архива счета")
        # # msgbox.setText(result['data']['fileNameArchive'])
        # msgbox.addButton(QtGui.QMessageBox.Ok)
        # return msgbox.exec_()

    def submit_account_passport_archive_signature(self, accountId, accountVersionRevision, fileSignature, fileNameSignature, wizard):

        url_ok, url = self.get_url_for_method('/account_command/$submit_account_passport_archive_signature')
        if not url_ok:
            return

        params = {}
        params['accountId'] = accountId
        params['accountVersionRevision'] = accountVersionRevision
        params['fileSignature'] = fileSignature
        params['fileNameSignature'] = fileNameSignature
        result = ''

        try:
            resp = requests.post(url=url, params={'org_id': QtGui.qApp.currentOrgId()}, json=json.loads(json.dumps(params)))
        except Exception as e:
            # QtGui.QMessageBox.critical(self, 'Внимание!', 'Ошибка отправки подписанного архива счета', QtGui.QMessageBox.Ok)
            # return
            wizard.page2 = CExportPageSaveFile(wizard)
            # wizard.page2.setSubTitle('Внимание!')
            wizard.page2.lblDir.setText('Ошибка отправки подписанного архива счета!')
            wizard.page2.edtDir.setVisible(False)
            wizard.page2.btnSelectDir.setVisible(False)
            wizard.addPage(wizard.page2)
            wizard.setPage(1)

        if not resp:
            wizard.page2 = CExportPageSaveFile(wizard)
            # wizard.page2.setSubTitle('Внимание!')
            wizard.page2.lblDir.setText('Ошибка отправки подписанного архива счета!')
            wizard.page2.edtDir.setVisible(False)
            wizard.page2.btnSelectDir.setVisible(False)
            wizard.addPage(wizard.page2)
            wizard.setPage(1)

        wizard.page2 = CExportPageSaveFile(wizard)
        # wizard.page2.setSubTitle('Успех!')
        wizard.page2.lblDir.setText('Архив счёта был успешно подписан и отправлен!')
        wizard.page2.edtDir.setVisible(False)
        wizard.page2.btnSelectDir.setVisible(False)
        wizard.addPage(wizard.page2)
        wizard.removePage(wizard.currentId())
        # msgbox = QtGui.QMessageBox()
        # msgbox.setIcon(QtGui.QMessageBox.Information)
        # msgbox.setWindowFlags(msgbox.windowFlags() | Qt.WindowStaysOnTopHint)
        # msgbox.setWindowTitle("Отправка подписанного архива счета")
        # msgbox.setText(result)
        # msgbox.addButton(QtGui.QMessageBox.Ok)
        # return msgbox.exec_()

    def send_package_account_for_payer(self, accounts):

        url_ok, url = self.get_url_for_method('/account_command/$send_package_account_for_payer')
        if not url_ok:
            return

        params = {}
        params['items'] = []
        for account_index in accounts:
            account_item = self.modelAccounts.items[account_index.row()]
            params['items'].append(account_item[0])
        params['isSendingByPackage'] = bool(len(accounts) > 1)

        try:
            resp = requests.post(url=url, params={'org_id': QtGui.qApp.currentOrgId()}, json=json.loads(json.dumps(params)))
        except Exception as e:
            QtGui.QMessageBox.critical(self, 'Внимание!', 'Ошибка отправки счетов плательщику!', QtGui.QMessageBox.Ok)
            return

        if resp:
            result = json.loads(resp.content)
            if result['success']:
                data = result['data']
                status = data['Envelope']['Body']['sendPackageAccountForPayerResponse'].get('status')
                account = data['Envelope']['Body']['sendPackageAccountForPayerResponse'].get('account')
                account_list = data['Envelope']['Body']['sendPackageAccountForPayerResponse'].get('accountList')
                result_message = 'Статус операции: {0}\n'.format(status['code'])
                if account:
                    system_error = account.get('statusChangeError')
                    if system_error:
                        result_message += '{0} - {1}'.format(system_error['errorCode'], system_error['userMessage'])
                QtGui.QMessageBox.information(self, 'Отправка счетов плательщику', result_message)
            else:
                QtGui.QMessageBox.critical(self, 'Внимание!', 'Ошибка отправки счетов плательщику:\n{0}'.format(result['note']), QtGui.QMessageBox.Ok)
        else:
            QtGui.QMessageBox.critical(self, 'Внимание!', 'Ошибка отправки счетов плательщику!', QtGui.QMessageBox.Ok)


    def send_all_account_for_payer(self):

        url_ok, url = self.get_url_for_method('/account_command/$send_all_account_for_payer')
        if not url_ok:
            return

        # params = {}
        report_period = firstMonthDay(self.edtDateFrom.date()).toPyDate().strftime("%Y-%m-%d")

        try:
            resp = requests.get(url=url, params={'report_period': report_period, 'org_id': QtGui.qApp.currentOrgId()})
        except Exception as e:
            QtGui.QMessageBox.critical(self, 'Внимание!', 'Ошибка отправки счетов плательщику!', QtGui.QMessageBox.Ok)
            return

        if resp:
            result = json.loads(resp.content)
            if result['success']:
                data = result['data']
                status = data['Envelope']['Body']['sendAllAccountForPayerResponse'].get('status')
                account = data['Envelope']['Body']['sendAllAccountForPayerResponse'].get('account')
                account_list = data['Envelope']['Body']['sendAllAccountForPayerResponse'].get('accountList')
                result_message = 'Статус операции: {0}\n'.format(status['code'])
                if account:
                    system_error = account.get('statusChangeError')
                    if system_error:
                        result_message += '{0} - {1}'.format(system_error['errorCode'], system_error['userMessage'])
                QtGui.QMessageBox.information(self, 'Отправка счетов плательщику', result_message)
            else:
                QtGui.QMessageBox.critical(self, 'Внимание!', 'Ошибка отправки счетов плательщику:\n{0}'.format(result['note']), QtGui.QMessageBox.Ok)
        else:
            QtGui.QMessageBox.critical(self, 'Внимание!', 'Ошибка отправки счетов плательщику!', QtGui.QMessageBox.Ok)


    def get_account_file(self, account_id):

        url_ok, url = self.get_url_for_method('/information_exchange/$search_account_file')
        if not url_ok:
            return

        search_filters = {'accountId': account_id, 'fileType': 'reportFromPayer'}
        try:
            resp = requests.post(url=url, params={'org_id': QtGui.qApp.currentOrgId()}, json=json.loads(json.dumps(search_filters)))
            if resp:
                result = json.loads(resp.content)
                if result['success']:
                    data = result['data']
                    account_file_items = data['Envelope']['Body']['searchAccountFileResponse']['accountFileItems']
                else:
                    QtGui.QMessageBox.critical(self, 'Внимание!', 'Ошибка поиска ответа плательщика:\n{0}'.format(result['note']), QtGui.QMessageBox.Ok)
                    return
            else:
                QtGui.QMessageBox.critical(self, 'Внимание!', 'Ошибка поиска ответа плательщика!', QtGui.QMessageBox.Ok)
                return
        except Exception as e:
            QtGui.QMessageBox.critical(self, 'Внимание!', 'При поиске ответа плательщика произошла непредвиденная ошибка!', QtGui.QMessageBox.Ok)
            return

        try:
            if account_file_items:
                information_exchange_id = account_file_items['accountFileItem']['informationExchangeId']
                url_ok, url = self.get_url_for_method('/information_exchange/$get_account_file')
                search_filters = {'informationExchangeId': information_exchange_id}
                resp = requests.post(url=url, params={'org_id': QtGui.qApp.currentOrgId()}, json=json.loads(json.dumps(search_filters)))
                if resp:
                    result = json.loads(resp.content)
                    if result['success']:
                        data = result['data']
                        account_file = data['Envelope']['Body']['getAccountFileResponse']
                        file_name = account_file['fileName']
                        binary_data = base64.b64decode(account_file['fileContent'])
                        path_to_archive = self.save_retrieved_data(file_name, binary_data)

                        wizard = CExportWizard(self, 'archiveGet')
                        # wizard.set_account_id(account_id)
                        wizard.set_file_path(path_to_archive)
                        wizard.set_file_name(file_name)
                        # wizard.set_file('')
                        wizard.exec_()

                        # QtGui.QMessageBox.information(self, 'Информация', 'Файл {0} с ответом плательщика был успешно получен!'.format(file_name), QtGui.QMessageBox.Ok)
                    else:
                        QtGui.QMessageBox.critical(self, 'Внимание!', 'Ошибка получения ответа плательщика:\n{0}'.format(result['note']), QtGui.QMessageBox.Ok)
                        return
                else:
                    QtGui.QMessageBox.critical(self, 'Внимание!', 'Ошибка получения ответа плательщика!', QtGui.QMessageBox.Ok)
                    return
            else:
                QtGui.QMessageBox.critical(self, 'Внимание!', 'Для счёта {0} не найдено ответа плательщика!'.format(account_id), QtGui.QMessageBox.Ok)
        except Exception as e:
            QtGui.QMessageBox.critical(self, 'Внимание!', 'При получении ответа плательщика произошла непредвиденная ошибка!', QtGui.QMessageBox.Ok)


    def save_retrieved_data(self, file_name, file):
        path = forceString(QtGui.qApp.preferences.appPrefs.get('GISOMSExportDir'))
        if not path:
            path = forceString(QDir.toNativeSeparators(QDir.homePath()))
            path = os.path.join(path, os.path.basename('GISOMS'))
            if not os.path.exists(path):
                os.mkdir(path)
        path = forceString(os.path.join(path, file_name))
        with open(path, 'wb+') as f:
            f.write(file)
            f.close()
        return path


class CEventsTableModel(CTableModel):
    class CDesignationsCol(CCol):
        #    """
        #        Ссылка в базу данных с простым разыменованием + масс подгрузка
        #    """
        def __init__(self, title, fields, designationChain, defaultWidth, alignment='l'):
            CCol.__init__(self, title, fields, defaultWidth, alignment)
            db = QtGui.qApp.db
            if not isinstance(designationChain, list):
                designationChain = [designationChain]
            self._caches = []
            for tableName, fieldName in designationChain:
                self._caches.append(CTableRecordCache(db, tableName, fieldName + ', id', 1000))

        def format(self, values):
            val = values[0]
            for cache in self._caches:
                recordId = forceRef(val)
                if recordId:
                    record = cache.get(recordId)
                    if record:
                        val = record.value(0)
                    else:
                        return QVariant()
                else:
                    return QVariant()
            return val

        def formats(self, values, uniqueIdList):
            val = values[0]
            for cache in self._caches:
                recordId = forceRef(val)
                if recordId:
                    filteredIdList = [recordId for recordId in uniqueIdList if not cache.has_key(recordId)]
                    if filteredIdList:
                        cache.weakFetch(recordId, filteredIdList)
            return self.format(values)

        def colHasKey(self, value):
            cache =  self._caches[0]
            return cache.has_key(value)

        def invalidateRecordsCache(self):
            for cache in self._caches:
                cache.invalidate()

    class CLocClientColumn(CCol):
        def __init__(self, title, fields, defaultWidth, clientCache):
            CCol.__init__(self, title, fields, defaultWidth, 'l')
            self.clientCache = clientCache

        def formats(self, values, idList):
            filteredIdList = [recordId for recordId in idList if not self.clientCache.has_key(recordId)]
            if filteredIdList:
                self.clientCache.fetch(filteredIdList)
            return self.format(values)

        def format(self, values):
            val = values[0]
            clientId = forceRef(val)
            clientRecord = self.clientCache.get(clientId)
            if clientRecord:
                name = formatNameInt(forceString(clientRecord.value('lastName')),
                                     forceString(clientRecord.value('firstName')),
                                     forceString(clientRecord.value('patrName')))
                return toVariant(name)
            return CCol.invalid

    class CLocClientBirthDateColumn(CCol):
        def __init__(self, title, fields, defaultWidth, clientCache, extraFields=[]):
            CCol.__init__(self, title, fields, defaultWidth, 'l')
            self.extraFields = extraFields
            self.clientCache = clientCache

        def format(self, values):
            val = values[0]
            clientId = forceRef(val)
            clientRecord = self.clientCache.get(clientId)
            if clientRecord:
                return toVariant(forceString(clientRecord.value('birthDate')))
            return CCol.invalid

    class CLocClientSexColumn(CCol):
        def __init__(self, title, fields, defaultWidth, clientCache, extraFields=[]):
            CCol.__init__(self, title, fields, defaultWidth, 'l')
            self.extraFields = extraFields
            self.clientCache = clientCache

        def format(self, values):
            val = values[0]
            clientId = forceRef(val)
            clientRecord = self.clientCache.get(clientId)
            if clientRecord:
                return toVariant(formatSex(clientRecord.value('sex')))
            return CCol.invalid

    class CLocEventMKBColumn(CCol):
        def __init__(self, title, fields, defaultWidth, extraFields=[], alignment='l', cacheMKB=None):
            CCol.__init__(self, title, fields, defaultWidth, alignment)
            self.extraFields = extraFields
            self._cache = cacheMKB

        def format(self, values):
            eventId = forceRef(values[0])
            self.weakFetch([eventId])
            result = self._cache.get(eventId)
            return result.get('mkb')

        def weakFetch(self, listId):
            listId = [i for i in listId if not self._cache.has_key(i)]
            if listId:
                db = QtGui.qApp.db
                tableEvent = db.table('Event')
                tableDiagnosis = db.table('Diagnosis')
                table = tableEvent.innerJoin(tableDiagnosis, "Diagnosis.`id` = getEventDiagnosis(Event.id)")
                cols = [tableEvent['id'], 'MKB', 'MKBEx']
                cond = [tableEvent['id'].inlist(listId)]
                query = db.query(db.selectStmt(table, cols, cond))
                while query.next():
                    record = query.record()
                    id = forceRef(record.value(0))
                    mkb = forceString(record.value(1))
                    mkbx = forceString(record.value(2))
                    val = {
                        'mkb': toVariant(mkb) if mkb else CCol.invalid,
                        'mkbx': toVariant(mkbx) if mkbx else CCol.invalid
                    }
                    self._cache.put(id, val)

            for i in listId:
                if not self._cache.has_key(i):
                    self._cache.put(i, {'mkb': CCol.invalid, 'mkbx': CCol.invalid})

        def invalidateRecordsCache(self):
            self._cache.invalidate()

    class CLocEventHealthGroupColumn(CCol):
        def __init__(self, title, fields, defaultWidth, extraFields=[], alignment='l', exportCache=None):
            CCol.__init__(self, title, fields, defaultWidth, alignment)
            self.extraFields = extraFields
            self._cache = exportCache

        def format(self, values):
            eventId = forceRef(values[0])
            self.weakFetch([eventId])
            result = self._cache.get(eventId)
            return result

        def weakFetch(self, listId):
            listId = [i for i in listId if not self._cache.has_key(i)]
            if listId:
                db = QtGui.qApp.db
                tableEvent = db.table('Event')
                tableHealthGroup = db.table('rbHealthGroup')
                table = tableEvent.innerJoin(tableHealthGroup, "rbHealthGroup.`id` = getEventHealthGroupDiagnostic(Event.id)")
                cols = [tableEvent['id'], 'code']
                cond = [tableEvent['id'].inlist(listId)]
                query = db.query(db.selectStmt(table, cols, cond))
                while query.next():
                    record = query.record()
                    id = forceRef(record.value(0))
                    name = forceString(record.value(1))
                    self._cache.put(id, toVariant(name) if name else CCol.invalid)

                for i in listId:
                    if not self._cache.has_key(i):
                        self._cache.put(i, CCol.invalid)

        def invalidateRecordsCache(self):
            self._cache.invalidate()

    class CLocEventResultColumn(CCol):
        def __init__(self, title, fields, defaultWidth, extraFields=[], alignment='l', exportCache=None):
            CCol.__init__(self, title, fields, defaultWidth, alignment)
            self.extraFields = extraFields
            self._cache = exportCache

        def format(self, values):
            eventId = forceRef(values[0])
            self.weakFetch([eventId])
            result = self._cache.get(eventId)
            return result

        def weakFetch(self, listId):
            listId = [i for i in listId if not self._cache.has_key(i)]
            if listId:
                db = QtGui.qApp.db
                tableEvent = db.table('Event')
                tableDiagnosticResult = db.table('rbDiagnosticResult')
                table = tableEvent.innerJoin(tableDiagnosticResult, "rbDiagnosticResult.`id` = getEventResultDiagnostic(Event.id)")
                cols = [tableEvent['id'], "concat(regionalCode, ' | ', name)"]
                cond = [tableEvent['id'].inlist(listId)]
                query = db.query(db.selectStmt(table, cols, cond))
                while query.next():
                    record = query.record()
                    id = forceRef(record.value(0))
                    name = forceString(record.value(1))
                    self._cache.put(id, toVariant(name) if name else CCol.invalid)

                for i in listId:
                    if not self._cache.has_key(i):
                        self._cache.put(i, CCol.invalid)

        def invalidateRecordsCache(self):
            self._cache.invalidate()

    class CLocEventSEFDColumn(CCol):
        def __init__(self, title, fields, defaultWidth, exportCache, extraFields=[], alignment='l'):
            CCol.__init__(self, title, fields, defaultWidth, alignment)
            self.extraFields = extraFields
            self._cache = exportCache

        def format(self, values):
            # externalId
            eventId = forceRef(values[0])
            self.weakFetch([eventId])
            result = self._cache.get(eventId)
            return result.get('externalId')

        # def formats(self, values, idList):
        #     db = QtGui.qApp.db
        #     eventId = forceRef(values[0])
        #
        #     findId = []
        #     for idx in idList:
        #         val = self._cache.get(idx, None)
        #         if val is None:
        #             findId.append(idx)
        #
        #     if findId:
        #         stmt = "SELECT master_id, externalId, success, note FROM Event_Export WHERE Event_Export.master_id in ({0}) AND Event_Export.system_id = (SELECT id FROM rbExternalSystem WHERE code = 'ФПУМП ГИС ОМС' limit 1)".format(', '.join([str(i) for i in findId]))
        #         query = db.query(stmt)
        #         while query.next():
        #             record = query.record()
        #             master_id = forceRef(record.value(0))
        #             externalId = forceString(record.value(1))
        #             success = forceString(record.value(2))
        #             note = forceString(record.value(3))
        #             self._cache[master_id] = {'externalId': externalId, 'success': success, 'note': note}
        #
        #         for idx in idList:
        #             val = self._cache.get(idx, None)
        #             if val is None:
        #                 self._cache[idx] = {'externalId': '', 'success': '', 'note': ''}
        #
        #     return self.format(values)

        def weakFetch(self, listId):
            listId = [i for i in listId if not self._cache.has_key(i)]
            if listId:
                db = QtGui.qApp.db
                stmt = "SELECT master_id, externalId, success, note FROM Event_Export WHERE Event_Export.master_id in ({0}) AND Event_Export.system_id = (SELECT id FROM rbExternalSystem WHERE code = 'ФПУМП ГИС ОМС' limit 1)".format(', '.join([str(i) for i in listId]))
                query = db.query(stmt)
                while query.next():
                    record = query.record()
                    event_id = forceRef(record.value(0))
                    externalId = forceString(record.value(1))
                    success = forceString(record.value(2))
                    if success == '1' and externalId:
                        success_txt = 'Успешно выгружено'
                    elif success == '0' and externalId:
                        success_txt = 'Выгружено с ошибками'
                    else:
                        success_txt = 'Не выгружено'
                    note = forceString(record.value(3))
                    val = {
                        'externalId': toVariant(externalId) if externalId else CCol.invalid,
                        'success': toVariant(success_txt) if success else CCol.invalid,
                        'note': toVariant(note) if note else CCol.invalid
                    }
                    self._cache.put(event_id, val)

            for i in listId:
                if not self._cache.has_key(i):
                    self._cache.put(i, {'externalId': CCol.invalid, 'success': CCol.invalid, 'note': CCol.invalid})

        def invalidateRecordsCache(self):
            self._cache.invalidate()

    class CLocEventSEFDStatusColumn(CCol):
        def __init__(self, title, fields, defaultWidth, exportCache, extraFields=[], alignment='l'):
            CCol.__init__(self, title, fields, defaultWidth, alignment)
            self.extraFields = extraFields
            self._cache = exportCache

        def format(self, values):
            # success
            eventId = forceRef(values[0])
            result = self._cache.get(eventId)
            return result.get('success', 'Не выгружено')

        def invalidateRecordsCache(self):
            self._cache.invalidate()

    class CLocEventSEFDNoteColumn(CCol):
        def __init__(self, title, fields, defaultWidth, exportCache, extraFields=[], alignment='l'):
            CCol.__init__(self, title, fields, defaultWidth, alignment)
            self.extraFields = extraFields
            self._cache = exportCache

        def format(self, values):
            # note
            eventId = forceRef(values[0])
            result = self._cache.get(eventId)
            return result.get('note')

        def invalidateRecordsCache(self):
            self._cache.invalidate()


    def __init__(self, parent):
        CTableModel.__init__(self, parent)
        db = QtGui.qApp.db
        self.cacheExport = CRecordCache(capacity=1000)
        self.cacheResult = CRecordCache(capacity=1000)
        self.cacheHealth = CRecordCache(capacity=1000)
        self.cacheMKB = CRecordCache(capacity=1000)
        self.cacheClient = CTableRecordCache(db, db.forceTable('Client'), 'id, lastName, firstName, patrName, birthDate, sex', capacity=1000)
        clientCol   = CEventsTableModel.CLocClientColumn( 'Ф.И.О.', ['client_id'], 60,  self.cacheClient)
        clientBirthDateCol = CEventsTableModel.CLocClientBirthDateColumn('Дата рожд.', ['client_id'], 20,  self.cacheClient, ['birthDate'])
        clientSexCol = CEventsTableModel.CLocClientSexColumn('Пол', ['client_id'], 5,  self.cacheClient, ['sex'])
        self.addColumn(CTextCol('Код события', ['id'], 30))
        self.addColumn(clientCol)
        self.addColumn(CTextCol('Код пациента', ['client_id'], 30))
        self.addColumn(clientBirthDateCol)
        self.addColumn(clientSexCol)
        self.addColumn(CDateCol('Назначен', ['setDate'],  10))
        self.addColumn(CDateCol('Выполнен', ['execDate'], 10))
        self.addColumn(CDateCol('След. явка', ['nextEventDate'], 10))
        self.addColumn(CEventsTableModel.CDesignationsCol('Договор',         ['contract_id'],('vrbContract', 'code'), 20))
        self.addColumn(CRefBookCol('Тип',  ['eventType_id'], 'EventType', 15))
        self.addColumn(CRefBookCol('МЭС',  ['MES_id'], 'mes.MES', 15, CRBComboBox.showCode))
        self.addColumn(CEventsTableModel.CLocEventMKBColumn('MKB', ['id'], 7, ['MKB'], cacheMKB=self.cacheMKB))
        self.addColumn(CRefBookCol('Врач', ['execPerson_id'], 'vrbPersonWithSpecialityAndOrgStr', 15))
        self.addColumn(CEnumCol('Первичный', ['isPrimary'], codeIsPrimary, 8))
        self.addColumn(CEnumCol('Порядок', ['order'], orderTexts, 8))
        self.addColumn(CRefBookCol('Результат события', ['result_id'], 'rbResult', 40, showFields=CRBComboBox.showCodeAndName))
        self.addColumn(CEventsTableModel.CLocEventResultColumn('Результат осмотра', ['id'], 7, ['diagnosticResult_id'], exportCache=self.cacheResult))
        self.addColumn(CTextCol('Номер документа', ['externalId'], 30))
        self.addColumn(CEventsTableModel.CLocEventHealthGroupColumn('Группа здоровья', ['id'], 7, ['healthGroup_id'], exportCache=self.cacheHealth)) # Тут кеш вынеси
        self.addColumn(CRefBookCol('Автор', ['createPerson_id'], 'vrbPerson', 15))
        self.addColumn(CEventsTableModel.CDesignationsCol('Направитель', ['relegateOrg_id'], ('Organisation', 'shortName'), 10))
        self.addColumn(CTextCol('Номер направления', ['srcNumber'], 10))
        self.addColumn(CDateCol('Дата направления', ['srcDate'], 10))
        self.addColumn(CEventsTableModel.CLocEventSEFDColumn('Идентификатор СЭФД', ['id'], 30,  exportCache=self.cacheExport))
        self.addColumn(CEventsTableModel.CLocEventSEFDStatusColumn('Статус СЭФД', ['id'], 30, exportCache=self.cacheExport))
        self.addColumn(CEventsTableModel.CLocEventSEFDNoteColumn('Доп. информация о СЭФД', ['id'], 30, exportCache=self.cacheExport))

        self.loadField('createPerson_id')
        self.loadField('prevEvent_id')
        self.loadField('relegateOrg_id')
        self.setTable('Event', recordCacheCapacity=1000)
        self.fetchSize = 150

        self._mapColumnToOrder ={'id'                 :'Event.id',
                                 'client_id'          :'CONCAT(Client.lastName, Client.firstName, Client.patrName)',
                                 'clientId'           :'Client.id',
                                 'birthDate'          :'Client.birthDate',
                                 'sex'                :'Client.sex',
                                 'setDate'            :'Event.setDate',
                                 'execDate'           :'Event.execDate',
                                 'nextEventDate'      :'Event.nextEventDate',
                                 'contract_id'        :'Event.contract_id',
                                 'eventType_id'       :'EventType.name',
                                 'MES_id'             :'mes.MES.code',
                                 'MKB'                :'Diagnosis.MKB',
                                 'MKBEx'              :'Diagnosis.MKBEx',
                                 'execPerson_id'      :'Event.execPerson_id',
                                 'isPrimary'          :'Event.isPrimary',
                                 'order'              :'Event.order',
                                 'result_id'          :'rbResult.name',
                                 'externalId'         :'Event.externalId',
                                 'healthGroup_id'     :'rbHealthGroup.code',
                                 'diagnosticResult_id':'rbDiagnosticResult.name',
                                 'createPerson_id'    :'Event.createPerson_id',
                                 'relegateOrg_id'     :'Organisation.shortName',
                                 'srcNumber'          :'Event.srcNumber',
                                 'srcDate'            :'Event.srcDate'
                                 }


    def getOrder(self, fieldName, column):
        if hasattr(self._cols[column], 'extraFields'):
            if len(self._cols[column].extraFields) > 0:
                fieldName = self._cols[column].extraFields[0]
        if column == 2:
            fieldName = 'clientId'
        return self._mapColumnToOrder[fieldName]

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return QVariant()
        column = index.column()
        row    = index.row()
        if role == Qt.DisplayRole: ### or role == Qt.EditRole:
            (col, values) = self.getRecordValues(column, row)
            colTitle = forceString(col.title())
            recordId = self.idList()[row]
            valueId = forceRef(values[0])

            if colTitle in ['MKB', 'Результат осмотра', 'Группа здоровья']:
                if not col._cache.has_key(recordId):
                    listId = self.idList()[max(0, row - self.fetchSize):(row + 100)]
                    if listId:
                        col.weakFetch(listId)
                        return col.format(values)
                else:
                    return col.format(values)
            elif colTitle in ['Ф.И.О.']:
                if not self.cacheClient.has_key(valueId):
                    listId = self.idList()[max(0, row - self.fetchSize):(row + 250)]
                    if listId:
                        listIdCol = [forceRef(self._recordsCache.map.get(i).value(col._fields[0])) for i in listId if self._recordsCache.map.get(i) is not None]
                        listIdColUnique = list({x for x in listIdCol if x is not None})
                        return col.formats(values, listIdColUnique)
                else:
                    return col.format(values)
            elif colTitle in ['Идентификатор СЭФД']:
                if not self.cacheExport.has_key(valueId):
                    listId = self.idList()[max(0, row - self.fetchSize):(row + 250)]
                    if listId:
                        col.weakFetch(listId)
                        return col.format(values)
                        # listIdCol = [forceRef(self._recordsCache.map.get(i).value(col._fields[0])) for i in listId if self._recordsCache.map.get(i) is not None]
                        # listIdColUnique = list({x for x in listIdCol if x is not None})
                        # return col.formats(values, listIdColUnique)
                else:
                    return col.format(values)
            elif colTitle in ['Договор', 'Направитель']:
                # if recordId == self.idList()[-1]:
                if not col.colHasKey(valueId):
                    listId = self.idList()
                    listIdCol = [forceRef(self._recordsCache.map.get(i).value(col._fields[0])) for i in listId if self._recordsCache.map.get(i) is not None]
                    listIdColUnique = list({x for x in listIdCol if x is not None})
                    return col.formats(values, listIdColUnique)
                else:
                    return col.format(values)
            else:
                return col.format(values)
        elif role == Qt.TextAlignmentRole:
            col = self._cols[column]
            return col.alignment()
        elif role == Qt.CheckStateRole:
            (col, values) = self.getRecordValues(column, row)
            return col.checked(values)
        elif role == Qt.ForegroundRole:
            (col, values) = self.getRecordValues(column, row)
            return col.getForegroundColor(values)
        elif role == Qt.BackgroundRole:
            (col, values) = self.getRecordValues(23, row)
            valueId = forceRef(values[0])
            if not self.cacheExport.has_key(valueId):
                listId = self.idList()[max(0, row - self.fetchSize):(row + 250)]
                if listId:
                    col.weakFetch(listId)
            export_data = self.cacheExport.get(valueId)
            if export_data.get('success') == 'Успешно выгружено':
                return toVariant(QtGui.QColor('lightGreen'))
            elif export_data.get('success') in ('Выгружено с ошибками', 'Не выгружено'):
                return toVariant(QtGui.QColor('tomato'))
            return col.getBackgroundColor(values)
        return QVariant()

    def getRecordValues(self, column, row):
        col = self._cols[column]
        if self._prevColumn != column or self._prevRow != row or self._prevData is None:
            recordId = self._idList[row]
            self._recordsCache.weakFetch(recordId, self._idList[max(0, row-10):(row+self.fetchSize)])
            record = self._recordsCache.get(recordId)
            self._prevData   = col.extractValuesFromRecord(record)
            self._prevColumn = column
            self._prevRow    = row
        return (col, self._prevData)

    def clearCache(self):
        self.cacheClient.invalidate()
        self.cacheExport.invalidate()
        self.cacheResult.invalidate()
        self.cacheHealth.invalidate()
        self.cacheMKB.invalidate()


class CInfoSEFDTableModel(QAbstractTableModel):

    def __init__(self, parent):
        QAbstractTableModel.__init__(self, parent)
        self.header = [
            'Тип документа (события)', 'Идентификатор СЭФД', 'Версия СЭФД', 'Версия перерасчёта СЭФД', 'Пациент', 'ТФОМС',
            'Дата окончания медицинского случая', 'Диагноз', 'КСГ', 'Услуги', 'Сумма', 'Медицинская организация',
            'Подразделение', 'ФЛК документа', 'ФЛК счёта', 'Статус СЭФД'
        ]
        self.items = []
        self._cols = []
        self.map_status_codes_to_names = {
            None: 'не задано',
            '000': 'черновик',
            '010': 'сохранён',
            '100': 'распределён в черновик счёта',
            '110': 'включён в один счёт',
            '120': 'получен ответ от плательщика на один счёт',
            '200': 'распределён в черновики нескольких счетов',
            '210': 'включен в несколько счетов',
            '220': 'получен ответ плательщика но несколько счетов',
            '500': 'помещён в «Ошибки счета»',
            '401': 'ошибка СЭМД',
            '402': 'ошибка сохранения СЭФД'
        }

    def columnCount(self, index=None, *args, **kwargs):
        return len(self.header)

    def rowCount(self, index=None, *args, **kwargs):
        return len(self.items)

    def flags(self, index):
        return Qt.ItemIsSelectable|Qt.ItemIsEnabled

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if orientation == Qt.Horizontal:
            if role == Qt.DisplayRole:
                return QVariant(self.header[section])
        return QVariant()

    def data(self, index, role=Qt.DisplayRole):
        column = index.column()
        row = index.row()
        if role == Qt.DisplayRole:
            item = self.items[row]
            if column in (8, 9):
                return QVariant(forceString(item[column]).replace(' | ', '\n'))
            elif column == 15:
                return QVariant(item[column] + ' | ' + self.map_status_codes_to_names.get(item[column], ''))
            else:
                return QVariant(item[column])
        return QVariant()

    def cols(self):
        return self._cols

    def load_data(self, items):
        self.items = items
        self.reset()


class CFPUMPAccountsModel(QAbstractTableModel):

    def __init__(self, parent):
        QAbstractTableModel.__init__(self, parent)
        self.header = ['Идентификатор', 'Тип счета', 'Статус', 'Версия', 'Плательщик', 'Кол-во пациентов', 'Кол-во случаев', 'Кол-во услуг', 'Заявленная сумма', 'Сумма по паспорту']
        self.items = []
        self._cols = []

    def columnCount(self, index=None, *args, **kwargs):
        return len(self.header)

    def rowCount(self, index=None, *args, **kwargs):
        return len(self.items)

    def flags(self, index):
        return Qt.ItemIsSelectable|Qt.ItemIsEnabled

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if orientation == Qt.Horizontal:
            if role == Qt.DisplayRole:
                return QVariant(self.header[section])
        return QVariant()

    def data(self, index, role=Qt.DisplayRole):
        column = index.column()
        row = index.row()
        if role == Qt.DisplayRole:
            item = self.items[row]
            if column == 1:
                return QVariant(self.map_account_type_codes_to_name.get(item[column], 'Не определено'))
            elif column == 2:
                return QVariant(self.map_account_status_codes_to_name.get(item[column], 'Не определено'))
            else:
                return QVariant(item[column])
        elif role == Qt.TextAlignmentRole:
            if column in [0, 1, 2, 4]:
                return QVariant(Qt.AlignLeft + Qt.AlignVCenter)
            else:
                return QVariant(Qt.AlignRight + Qt.AlignVCenter)
        return QVariant()

    def cols(self):
        return self._cols

    def load_data(self, items):
        self.items = items
        self.reset()

class CFPUMPAccountPatientModel(QAbstractTableModel):

    def __init__(self, parent):
        QAbstractTableModel.__init__(self, parent)
        self.header = ['ОИП']
        self.items = []
        self._cols = []

    def columnCount(self, index=None, *args, **kwargs):
        return len(self.header)

    def rowCount(self, index=None, *args, **kwargs):
        return len(self.items)

    def flags(self, index):
        return Qt.ItemIsSelectable|Qt.ItemIsEnabled

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if orientation == Qt.Horizontal:
            if role == Qt.DisplayRole:
                return QVariant(self.header[section])
        return QVariant()

    def data(self, index, role=Qt.DisplayRole):
        column = index.column()
        row = index.row()
        if role == Qt.DisplayRole:
            item = self.items[row]
            return QVariant(item[column])
        return QVariant()

    def cols(self):
        return self._cols

    def load_data(self, items):
        self.items = items
        self.reset()


class CFPUMPAccountSEFDModel(QAbstractTableModel):

    def __init__(self, parent):
        QAbstractTableModel.__init__(self, parent)
        self.header = ['Идентификатор', 'Тип', 'Версия', 'Дата завершения', 'ОИП', 'Номер медкарты', 'Диагноз', 'Должность врача', 'Код подразделения', 'Кол-во услуг', 'Услуги', 'Сумма']
        self.items = []
        self._cols = []

    def columnCount(self, index=None, *args, **kwargs):
        return len(self.header)

    def rowCount(self, index=None, *args, **kwargs):
        return len(self.items)

    def flags(self, index):
        return Qt.ItemIsSelectable|Qt.ItemIsEnabled

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if orientation == Qt.Horizontal:
            if role == Qt.DisplayRole:
                return QVariant(self.header[section])
        return QVariant()

    def data(self, index, role=Qt.DisplayRole):
        column = index.column()
        row = index.row()
        if role == Qt.DisplayRole:
            item = self.items[row]
            # ['Идентификатор', 'Тип', 'Версия', 'Дата завершения', 'ОИП', 'Номер медкарты', 'Диагноз', 'Должность врача', 'Код подразделения', 'Кол-во услуг', 'Услуги', 'Сумма']
            if column == 0:
                return QVariant(item['pmdId']['pmdId'])
            elif column == 1:
                pmd_type = item['pmdId'].get('pmdType')
                if pmd_type == 'amb':
                    return QVariant('АМБ')
                elif pmd_type == 'stc':
                    return QVariant('СТЦ')
                elif pmd_type == 'smp':
                    return QVariant('СМП')
                else:
                    return QVariant('Не определено')
            elif column == 2:
                return QVariant(item['pmdId']['pmdVersionRevision'])
            elif column == 3:
                end_date = item.get('pmdEndDate')
                if end_date:
                    return QVariant(QDate.fromString(end_date, Qt.ISODate).toString('dd.MM.yyyy'))
                else:
                    return QVariant()
            elif column == 4:
                if item['patient']:
                    return QVariant(item['patient'].get('patientOip'))
                else:
                    return QVariant()
            elif column == 5:
                return QVariant(item['pmdNumber'])
            elif column == 6:
                return QVariant(item['diseaseCode'])
            elif column == 7:
                return QVariant(item.get('positionName'))
            elif column == 8:
                return QVariant(item.get('departmentCode'))
            elif column == 9:
                return QVariant(item['servicesCount'])
            elif column == 10:
                services = item.get('services', [])
                if services:
                    if not isinstance(services, list):
                        services = [services]
                    return QVariant('\n'.join([service['serviceCode'] for service in services]))
                else:
                    return QVariant()
            elif column == 11:
                return QVariant('{:.2f}'.format(Decimal(item.get('accountUnitCost', "0.0")) / 100))
        elif role == Qt.TextAlignmentRole:
            if column in [9, 11]:
                return QVariant(Qt.AlignRight + Qt.AlignVCenter)
            else:
                return QVariant(Qt.AlignLeft + Qt.AlignVCenter)
        return QVariant()

    def cols(self):
        return self._cols

    def load_data(self, items):
        self.items = items
        self.reset()

    #
    # def setHeader(self, header):
    #     self._cols = []
    #     self.header = header
    #     for clmnTitle in header:
    #         self._cols.append(Col(clmnTitle))
    #     self.reset()
    #
    # def setHeaderEn(self, header):
    #     self.headerEn = header
    #
    # def setItems(self, items):
    #     self._items = items
    #     self.loadData(items)
    #

    #
    # def getHeader(self):
    #     return self.header
    #
    # def getItems(self):
    #     return self.items
    #
    # def item(self, row, column):
    #     return self.items[row][column]
    #
    # def getLen(self):
    #     return len(self.items)
    #
    # def filter(self, filters=None):
    #     if filters:
    #         filterIterms = []
    #
    #         for values in self._items:
    #             status = True
    #             if 'begDate' in filters and status:
    #                 idx = self.headerEn.index(filters['begDate'][0])
    #                 begDate = forceDate(datetime.strptime(values[idx], "%d.%m.%Y %H:%M"))
    #                 if begDate < filters['begDate'][1]:
    #                     status = False
    #
    #             if 'endDate' in filters and status:
    #                 idx = self.headerEn.index(filters['endDate'][0])
    #                 begDate = forceDate(datetime.strptime(values[idx], "%d.%m.%Y %H:%M"))
    #                 if begDate > filters['endDate'][1]:
    #                     status = False
    #
    #             if 'directions' in filters and status:
    #                 idx = self.headerEn.index(filters['directions'][0])
    #                 if filters['directions'][1] == 0:
    #                     pass
    #                 elif filters['directions'][1] == 1:
    #                     if values[idx]:
    #                         if self.lpuFullName == values[idx].replace('. ', '.'):
    #                             status = False
    #                     else:
    #                         status = False
    #                 elif filters['directions'][1] == 2:
    #                     if values[idx]:
    #                         if self.lpuFullName != values[idx].replace('. ', '.'):
    #                             status = False
    #
    #             if 'statusName' in filters and status:
    #                 if filters['statusName'][1]:
    #                     idx = self.headerEn.index(filters['statusName'][0])
    #                     if values[idx] not in filters['statusName'][1]:
    #                         status = False
    #
    #             if 'organisation' in filters and status:
    #                 if filters['organisation'][1]:
    #                     idx = self.headerEn.index(filters['organisation'][0])
    #                     if values[idx] not in filters['organisation'][1]:
    #                         status = False
    #
    #             if status:
    #                 filterIterms.append(values)
    #
    #         self.loadData(filterIterms)
    #     else:
    #         self.loadData(self._items)
    #
    # def sort(self, column, order=Qt.AscendingOrder):
    #     reverse = order == Qt.DescendingOrder
    #     if column in (0, 1, 2):
    #         self.items.sort(key=lambda x: forceDateTime(datetime.strptime(x[column], '%d.%m.%Y %H:%M')) if x and x[column] else None, reverse=reverse)
    #     elif column == 3:
    #         self.items.sort(key=lambda x: forceDate(datetime.strptime(x[column], '%d.%m.%Y')) if x else None, reverse=reverse)
    #     else:
    #         self.items.sort(key=lambda x: forceString(x[column]).lower() if x else None, reverse=reverse)
    #     self.reset()


class CExportWizard(CAbstractExportWizard):
    def __init__(self, parent = None, regime = None):
        self.regime = regime
        if regime == 'passport':
            title = 'Просмотр и подпись паспорта счёта'
        elif regime == 'archiveGet':
            title = 'Получение ответа плательщика'
        elif regime == 'archiveSign':
            title = 'Получение и подпись файлов счёта'
        else:
            title = ''
        CAbstractExportWizard.__init__(self, parent, title)
        self.setOptions(QtGui.QWizard.NoBackButtonOnStartPage | QtGui.QWizard.NoDefaultButton)
        self._parent = parent
        self.file = None
        self.file_name = None
        self.account_id = None
        self.account_version = None
        self.signature = None
        self.file_signature = None
        self.file_path = None
        self.page1 = CExportPageOpenSignFile(self)
        self.addPage(self.page1)

        if regime == 'archiveGet':
            # self.page2 = CExportPageSaveFile(self)
            # self.addPage(self.page2)
            self.page1.btnSign.setVisible(False)
            # self.page1.btnOpen.setText('Сохранить')
        # else:
        #     self.page2.lblDir.setText('Укажите место сохранения файла')
        #     self.page2.setSubTitle('Паспорт откроется после нажатия на кнопку "Завершить"')


    def getTmpDir(self):
        return CAbstractExportWizard.getTmpDir(self)

    def set_file(self, file):
        self.file = file

    def set_file_path(self, file_path):
        self.file_path = file_path

    def set_file_name(self, file_name):
        self.file_name = file_name
        if self.regime == 'passport':
            self.page1.lblFileName.setText('Был получен файл {0}.\nЖелаете открыть на просмотр?'.format(self.file_name))
        else:
            self.page1.lblFileName.setText('Был получен архив {0}.\nЖелаете открыть?'.format(self.file_name))

    def set_account_id(self, account_id):
        self.account_id = account_id

    def set_account_version(self, version):
        self.account_version = version

    def set_signature(self, signature, file_signature):
        self.signature = signature
        self.file_signature = file_signature


class CExportPageOpenSignFile(QtGui.QWizardPage, Ui_ExportGISOMSPage1):
    def __init__(self, parent):
        # CAbstractExportPage2.__init__(self, parent,  'GISOMS')
        QtGui.QWizardPage.__init__(self, parent)
        self._parent = parent
        self.setupUi(self)
        prefs = QtGui.qApp.preferences.appPrefs
        # self.lblFileName.setText('Был получен файл {0}.\nЖелаете открыть на просмотр или подписать?'.format(parent.file_name))
        # self.setTitle('Получен файл')

    @pyqtSignature('')
    def on_btnOpen_clicked(self):
        if self._parent.regime == 'passport':
            try:
                webbrowser.open_new(self._parent.file_path)
            except Exception as e:
                pass
        else:
            try:
                os.startfile(self._parent.file_path)
            except Exception as e:
                pass

    @pyqtSignature('')
    def on_btnSign_clicked(self):
        # self._parent.page2 = CExportPageSaveFile(self._parent)
        if self._parent.regime == 'passport':
            self._parent._parent.submit_account_passport_signature(self._parent.account_id, self._parent.account_version, self._parent.file_signature, self._parent.file_name, self._parent)
        elif self._parent.regime == 'archiveSign':
            self._parent._parent.submit_account_passport_archive_signature(self._parent.account_id, self._parent.account_version, self._parent.file_signature, self._parent.file_name, self._parent)
        # self._parent.close()

        # page2 = self._parent.page2
        # self._parent.addPage(page2)
        # page2.edtDir.setVisible(False)
        # page2.lblDir.setText('Паспорт был успешно получен и подписан!')
        # self._parent.setPage(1)


class CExportPageSaveFile(CAbstractExportPage2):
    def __init__(self, parent):
        CAbstractExportPage2.__init__(self, parent,  'GISOMS')
        self.setTitle('')
        self.setSubTitle('')

    def saveExportResults(self):
        if self._parent.regime == 'passport':
            return True
        else:
            return True

    def validatePage(self):
        success = True
        # success = self.moveFiles(self.fileList) if self.fileList else True

        # if success:
        #     QtGui.qApp.preferences.appPrefs[
        #         '%sExportDir' % self.prefix] = toVariant(self.edtDir.text())
        #     self.wizard().setAccountExposeDate()
        return success
