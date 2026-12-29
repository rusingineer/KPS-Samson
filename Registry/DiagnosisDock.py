# -*- coding: utf-8 -*-
#############################################################################
##
## Copyright (C) 2006-2012 Chuk&Gek and Vista Software. All rights reserved.
## Copyright (C) 2012-2022 SAMSON Group. All rights reserved.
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
from PyQt4.QtCore import Qt, QString, QDate, QSize, QVariant, pyqtSignature, SIGNAL

from library.DialogBase                import CConstructHelperMixin
from library.DockWidget                import CDockWidget
from library.ICDUtils                  import getMKBName
from library.InDocTable import CDateInDocTableCol, CEnumInDocTableCol, CInDocTableCol, CInDocTableModel
from library.PreferencesMixin          import CContainerPreferencesMixin, CPreferencesMixin
from library.TableModel import CTableModel, CRefBookCol, CDateCol, CEnumCol
from library.Utils                     import forceBool, forceDate, forceInt, forceRef, forceString, formatBool, getPref, setPref, toVariant

from DataCheck.LocalLogicalControlDiagnosisLUD import CLocalLogicalControlDiagnosisLUD
from RefBooks.TempInvalidState         import CTempInvalidState
from Registry.ChangeMKBEditDialog      import CChangeMKBEditDialog
from Registry.ChangePeriodDiagnosisLUD import CChangePeriodDiagnosisLUD
from Registry.ChangeDispanserBegDateLUD import CChangeDispanserBegDateLUD
from Registry.Utils                    import deleteTempInvalid, getRightEditTempInvalid

from Surveillance.ChangeDispanserPerson import CChangeDispanserPerson

from Users.Rights                      import urChangeDiagnosis, urChangeMKB, urLocalControlLUD, urChangePeriodDiagnosis

from Registry.Ui_DignosisDockContent   import Ui_Form


class CDiagnosisDockWidget(CDockWidget):
    def __init__(self, parent):
        CDockWidget.__init__(self, parent)
        self.setWindowTitle(u'ЛУД')
        self.setFeatures(QtGui.QDockWidget.AllDockWidgetFeatures)
        self.setAllowedAreas(Qt.LeftDockWidgetArea|Qt.RightDockWidgetArea)
        self.content = None
        self.contentPreferences = {}
        self.connect(QtGui.qApp, SIGNAL('dbConnectionChanged(bool)'), self.onConnectionChanged)


    def loadPreferences(self, preferences):
        self.contentPreferences = getPref(preferences, 'content', {})
        CDockWidget.loadPreferences(self, preferences)
        if isinstance(self.content, CPreferencesMixin):
            self.content.loadPreferences(self.contentPreferences)


    def savePreferences(self):
        result = CDockWidget.savePreferences(self)
        self.updateContentPreferences()
        setPref(result,'content',self.contentPreferences)
        return result


    def updateContentPreferences(self):
        if isinstance(self.content, CPreferencesMixin):
            self.contentPreferences = self.content.savePreferences()


    def onConnectionChanged(self, value):
        if value:
            self.onDBConnected()
        else:
            self.onDBDisconnected()


    def onDBConnected(self):
        self.setWidget(None)
        if self.content:
            self.content.setParent(None)
            self.content.deleteLater()
        self.content = CDiagnosisDockContent(self)
        self.content.loadPreferences(self.contentPreferences)
        self.setWidget(self.content)
        self.emit(SIGNAL('contentCreated(QDockWidget*)'), self)


    def onDBDisconnected(self):
        self.setWidget(None)
        if self.content:
            self.updateContentPreferences()
            self.content.setParent(None)
            self.content.deleteLater()
        self.content = QtGui.QLabel(u'необходимо\nподключение\nк базе данных', self)
        self.content.setAlignment(Qt.AlignHCenter | Qt.AlignVCenter)
        self.content.setDisabled(True)
        self.setWidget(self.content)
        self.emit(SIGNAL('contentDestroyed(QDockWidget*)'), self)


class CDiagnosisDockContent(QtGui.QWidget, Ui_Form, CConstructHelperMixin, CContainerPreferencesMixin):
    def __init__(self, parent):
        QtGui.QWidget.__init__(self, parent)

        db = QtGui.qApp.db
        self.dtidBase = forceRef(db.translate('rbDiagnosisType', 'code', '2', 'id'))
        self.dtidAcomp = forceRef(db.translate('rbDiagnosisType', 'code', '9', 'id'))
        self.dtidModified = forceRef(db.translate('rbDiagnosisType', 'code', '99', 'id'))
        self.dtidPreliminary = forceRef(db.translate('rbDiagnosisType', 'code', '7', 'id'))
        self.dtidConcomitant = forceRef(db.translate('rbDiagnosisType', 'code', '11', 'id'))

        self.dcidAcute = forceRef(db.translate('rbDiseaseCharacter', 'code', '1', 'id'))
        self.dcidChronical = forceRef(db.translate('rbDiseaseCharacter', 'code', '3', 'id'))

        self.addModels('Chronical', CChronicalModel(self, self.dcidChronical))
        self.addModels('Acute', CAcuteModel(self, self.dcidAcute))
        self.addModels('ChronicalPreliminary', CChronicalPreliminaryModel(self, self.dcidChronical))
        self.addModels('AcutePreliminary', CAcutePreliminaryModel(self, self.dcidAcute))
        self.addModels('Factor', CFactorModel(self))
        self.addModels('TempInvalid', CTempInvalidModel(self, 0))
        self.addModels('Disability', CDisabilityModel(self, 1))
        self.addModels('VitalRestriction', CDisabilityModel(self, 2))
        self.addModels('AllergyBox', CAllergyBoxModel(self))
        self.addModels('IntoleranceMedicamentBox', CIntoleranceMedicamentBoxModel(self))
        self.addObject('actChronicalChangeMKB',  QtGui.QAction(u'Исправить шифр МКБ', self))
        self.addObject('actCronicalShowEvents',  QtGui.QAction(u'Показать обращения', self))
        self.addObject('actCronicalChangeDiagnosis', QtGui.QAction(u'Изменить диагноз', self))
        self.addObject('actChronicalCheck',  QtGui.QAction(u'Контроль ЛУД', self))
        self.addObject('actChronicalChangePeriod',  QtGui.QAction(u'Изменить период', self))
        self.addObject('actChronicalUpdDispanserDate', QtGui.QAction(u'Изменить дату постановки на учет', self))
        self.addObject('actChangePersonDN', QtGui.QAction(u'Изменить врача ДН', self))
        self.addObject('actAcuteChangeMKB',      QtGui.QAction(u'Исправить шифр МКБ', self))
        self.addObject('actAcuteShowEvents',     QtGui.QAction(u'Показать обращения', self))
        self.addObject('actAcuteChangeDiagnosis',QtGui.QAction(u'Изменить диагноз', self))
        self.addObject('actAcuteCheck',  QtGui.QAction(u'Контроль ЛУД', self))
        self.addObject('actAcuteChangePeriod',  QtGui.QAction(u'Изменить период', self))
        self.addObject('actTempInvalidFind',     QtGui.QAction(u'Найти документ', self))
        self.addObject('actTempInvalidDelete',   QtGui.QAction(u'Удалить документ', self))

#        self.timer = QTimer(self)
#        self.timer.setObjectName('timer')
#        self.timer.setInterval(60*1000) # раз в минуту

        self.setupUi(self)

        self.setModels(self.tblChronical,   self.modelChronical,   self.selectionModelChronical)
        self.setModels(self.tblAcute,       self.modelAcute,       self.selectionModelAcute)
        self.setModels(self.tblChronicalPreliminary, self.modelChronicalPreliminary, self.selectionModelChronicalPreliminary)
        self.setModels(self.tblAcutePreliminary, self.modelAcutePreliminary, self.selectionModelAcutePreliminary)
        self.setModels(self.tblFactor,      self.modelFactor,      self.selectionModelFactor)
        self.setModels(self.tblTempInvalid, self.modelTempInvalid, self.selectionModelTempInvalid)
        self.setModels(self.tblDisability,  self.modelDisability,  self.selectionModelDisability)
        self.setModels(self.tblVitalRestriction,  self.modelVitalRestriction,  self.selectionModelVitalRestriction)
        self.setModels(self.tblAllergyBox,  self.modelAllergyBox,  self.selectionModelAllergyBox)
        self.setModels(self.tblIntoleranceMedicamentBox,  self.modelIntoleranceMedicamentBox,  self.selectionModelIntoleranceMedicamentBox)

        self.cmbFactorFilterSpeciality.setTable('rbSpeciality', order='name')
        self.cmbFactorFilterMKB.setTable('vrbMKBZ', order='code')
        self.cmbFactorFilterSpeciality.setValue(0)
        self.cmbFactorFilterMKB.setValue(0)
        self.filterFactorSpeciality = None
        self.filterFactorMKB = None
        self.tblChronical.createPopupMenu([  self.actChronicalChangeMKB,
                                             self.actCronicalShowEvents,
                                             self.actCronicalChangeDiagnosis,
                                             self.actChronicalCheck,
                                             self.actChronicalChangePeriod,
                                             self.actChronicalUpdDispanserDate,
                                             self.actChangePersonDN])
        self.tblAcute.createPopupMenu(      [self.actAcuteChangeMKB,
                                             self.actAcuteShowEvents,
                                             self.actAcuteChangeDiagnosis,
                                             self.actAcuteCheck,
                                             self.actAcuteChangePeriod])
        self.tblTempInvalid.createPopupMenu([self.actTempInvalidFind,
                                             '-',
                                             self.actTempInvalidDelete])
        self.tblChronical.enableColsHide()
        self.tblAcute.enableColsHide()
        self.tblChronicalPreliminary.enableColsHide()
        self.tblAcutePreliminary.enableColsHide()
        self.connect(QtGui.qApp, SIGNAL('currentClientIdChanged()'), self.updateTables)
        self.connect(QtGui.qApp, SIGNAL('currentClientInfoChanged()'), self.updateTables)


    def sizeHint(self):
        return QSize(10, 10)


    def updateTables(self):
        if not QtGui.qApp.db.isOpen():
            return
        self.clientId = QtGui.qApp.currentClientId()
        self.updateTablesDiagnosis()
        self.updateTablesPreliminaryDiagnosis()
        self.updateTablesFactor()
        self.modelTempInvalid.loadData(self.clientId)
        self.modelDisability.loadData(self.clientId)
        self.modelVitalRestriction.loadData(self.clientId)
        self.updateBloodType(self.clientId)
        self.modelAllergyBox.loadData(self.clientId)
        self.modelIntoleranceMedicamentBox.loadData(self.clientId)


    def updateTablesDiagnosis(self):
        showAccomp   = self.chkShowAccomp.isChecked()
        showModified = self.chkShowModified.isChecked()
        self.modelChronical.loadData(self.clientId, showAccomp, showModified)
        self.modelAcute.loadData(self.clientId, showAccomp, showModified)


    def updateTablesPreliminaryDiagnosis(self):
        showAccomp   = self.chkShowAccompPreliminary.isChecked()
        self.modelChronicalPreliminary.loadData(self.clientId, showAccomp)
        self.modelAcutePreliminary.loadData(self.clientId, showAccomp)


    def updateTablesFactor(self):
        self.modelFactor.loadData(self.clientId,  self.filterFactorSpeciality, self.filterFactorMKB, self.cmbFactorFilterMKB.code())


    def updateBloodType(self, clientId):
        if clientId:
            db = QtGui.qApp.db
            tableClient = db.table('Client')
            tableBloodType = db.table('rbBloodType')
            queryTable = tableClient.leftJoin(tableBloodType, tableBloodType['id'].eq(tableClient['bloodType_id']))
            records = db.getRecordList(queryTable, tableBloodType['name'].name(), tableClient['id'].eq(clientId))
        else:
            records = []
        bloodTypeName = forceString(records[0].value('name')) if records else ''
        self.lblBloodTypeBox.setText(bloodTypeName if bloodTypeName else u'не указано')


    def changeMKB(self, diagnosisId):
        if diagnosisId:
            dialog = CChangeMKBEditDialog(self)
            dialog.load(diagnosisId)
            if dialog.exec_():
                self.updateTables()


    def changeDiagnosis(self, diagnosisId):
        self.updateTables()


    def setEventFilterByDiagnosis(self, diagnosisId):
        if diagnosisId:
            db = QtGui.qApp.db
            tableDiagnosis = db.table('Diagnosis')
            tableDiagnostic = db.table('Diagnostic')
            tableEvent = db.table('Event')
            queryTable = tableDiagnosis.leftJoin(tableDiagnostic, tableDiagnostic['diagnosis_id'].eq(tableDiagnosis['id']))
            queryTable = queryTable.leftJoin(tableEvent, tableDiagnostic['event_id'].eq(tableEvent['id']))
            eventIdList = db.getDistinctIdList(queryTable,  tableEvent['id'].name(), [tableDiagnosis['id'].eq(diagnosisId), tableEvent['deleted'].eq(0)], ['Event.execDate DESC', 'Event.id'])
            QtGui.qApp.setEventList(eventIdList)


    @pyqtSignature('int')
    def on_cmbFactorFilterSpeciality_currentIndexChanged(self, index):
        self.filterFactorSpeciality = self.cmbFactorFilterSpeciality.value()
        self.clientId = QtGui.qApp.currentClientId()
        if self.clientId:
            self.modelFactor.loadData(self.clientId, self.filterFactorSpeciality, self.filterFactorMKB)


    @pyqtSignature('int')
    def on_cmbFactorFilterMKB_currentIndexChanged(self, index):
        self.filterFactorMKB = self.cmbFactorFilterMKB.value()
        self.clientId = QtGui.qApp.currentClientId()
        if self.clientId:
            self.modelFactor.loadData(self.clientId, self.filterFactorSpeciality, self.filterFactorMKB, self.cmbFactorFilterMKB.code())


    @pyqtSignature('bool')
    def on_chkShowAccomp_toggled(self, checked):
        self.updateTablesDiagnosis()


    @pyqtSignature('bool')
    def on_chkShowAccompPreliminary_toggled(self, checked):
        self.updateTablesPreliminaryDiagnosis()


    @pyqtSignature('bool')
    def on_chkShowModified_toggled(self, checked):
        self.updateTablesDiagnosis()


#    def popupMenuTblChronicalAboutToShow(self):
    @pyqtSignature('')
    def on_tblChronical_popupMenuAboutToShow(self):
        row = self.tblChronical.currentIndex().row()
        self.actChronicalChangeMKB.setEnabled(row>=0 and QtGui.qApp.userHasRight(urChangeMKB))
        self.actCronicalShowEvents.setEnabled(row>=0 and QtGui.qApp.canFindEvent())
        self.actCronicalChangeDiagnosis.setEnabled(row>=0 and QtGui.qApp.userHasRight(urChangeDiagnosis))
        self.actChronicalCheck.setEnabled(row>=0 and QtGui.qApp.userHasRight(urLocalControlLUD))
        self.actChronicalChangePeriod.setEnabled(row>=0 and QtGui.qApp.userHasRight(urChangePeriodDiagnosis))
        self.actChronicalUpdDispanserDate.setEnabled(row>=0 and QtGui.qApp.userHasRight(urChangePeriodDiagnosis))
        self.actChangePersonDN.setEnabled(row >= 0 and QtGui.qApp.userHasRight(urChangePeriodDiagnosis))


#    def popupMenuTblAcuteAboutToShow(self):
    @pyqtSignature('')
    def on_tblAcute_popupMenuAboutToShow(self):
        row = self.tblAcute.currentIndex().row()
        self.actAcuteChangeMKB.setEnabled(row>=0 and QtGui.qApp.userHasRight(urChangeMKB))
        self.actAcuteShowEvents.setEnabled(row>=0 and QtGui.qApp.canFindEvent())
        self.actAcuteChangeDiagnosis.setEnabled(row>=0 and QtGui.qApp.userHasRight(urChangeDiagnosis))
        self.actAcuteCheck.setEnabled(row>=0 and QtGui.qApp.userHasRight(urLocalControlLUD))
        self.actAcuteChangePeriod.setEnabled(row>=0 and QtGui.qApp.userHasRight(urChangePeriodDiagnosis))


#    def popupMenuTblTempInvalidAboutToShow(self):
    @pyqtSignature('')
    def on_tblTempInvalid_popupMenuAboutToShow(self):
        row = self.tblTempInvalid.currentIndex().row()
        self.actTempInvalidFind.setEnabled(row>=0 and QtGui.qApp.canFindEvent())
        tempInvalidId = self.modelTempInvalid.getTempInvalidId(row) if row>=0 else None
        self.actTempInvalidDelete.setEnabled(row>=0 and getRightEditTempInvalid(tempInvalidId))


    @pyqtSignature('')
    def on_actChronicalChangeMKB_triggered(self):
        row = self.tblChronical.currentIndex().row()
        diagnosisId = self.modelChronical.getDiagnosisId(row)
        self.changeMKB(diagnosisId)


    @pyqtSignature('')
    def on_actChronicalCheck_triggered(self):
        CLocalLogicalControlDiagnosisLUD(self, True, False).exec_()


    @pyqtSignature('')
    def on_actChronicalChangePeriod_triggered(self):
        row = self.tblChronical.currentIndex().row()
        diagnosisId = self.modelChronical.getDiagnosisId(row)
        dialog = CChangePeriodDiagnosisLUD(self)
        dialog.load(diagnosisId)
        if dialog.exec_():
            self.updateTables()
            logicalControl = CLocalLogicalControlDiagnosisLUD(self, True, False)
            logicalControl.setCurrentDiagnosisId(diagnosisId)
            logicalControl.on_btnStartControlLocalLUD_clicked()
            logicalControl.exec_()


    @pyqtSignature('')
    def on_actChronicalUpdDispanserDate_triggered(self):
        row = self.tblChronical.currentIndex().row()
        diagnosisId = self.modelChronical.getDiagnosisId(row)
        dialog = CChangeDispanserBegDateLUD(self)
        dialog.load(diagnosisId)
        if dialog.exec_():
            self.updateTables()


    @pyqtSignature('')
    def on_actChangePersonDN_triggered(self):
        row = self.tblChronical.currentIndex().row()
        diagnosisId = self.modelChronical.getDiagnosisId(row)
        dialog = CChangeDispanserPerson(self)
        dialog.load(diagnosisId)
        if dialog.exec_():
            self.updateTables()


    @pyqtSignature('')
    def on_actCronicalShowEvents_triggered(self):
        row = self.tblChronical.currentIndex().row()
        diagnosisId = self.modelChronical.getDiagnosisId(row)
        self.setEventFilterByDiagnosis(diagnosisId)


    @pyqtSignature('')
    def on_actCronicalChangeDiagnosis_triggered(self):
        row = self.tblChronical.currentIndex().row()
        diagnosisId = self.modelChronical.getDiagnosisId(row)
        self.changeDiagnosis(diagnosisId)


    @pyqtSignature('')
    def on_actAcuteChangeMKB_triggered(self):
        row = self.tblAcute.currentIndex().row()
        diagnosisId = self.modelAcute.getDiagnosisId(row)
        self.changeMKB(diagnosisId)


    @pyqtSignature('')
    def on_actAcuteCheck_triggered(self):
        CLocalLogicalControlDiagnosisLUD(self, False, True).exec_()


    @pyqtSignature('')
    def on_actAcuteChangePeriod_triggered(self):
        row = self.tblAcute.currentIndex().row()
        diagnosisId = self.modelAcute.getDiagnosisId(row)
        dialog = CChangePeriodDiagnosisLUD(self)
        dialog.load(diagnosisId)
        if dialog.exec_():
            self.updateTables()
            logicalControl = CLocalLogicalControlDiagnosisLUD(self, False, True)
            logicalControl.setCurrentDiagnosisId(diagnosisId)
            logicalControl.on_btnStartControlLocalLUD_clicked()
            logicalControl.exec_()


    @pyqtSignature('')
    def on_actAcuteShowEvents_triggered(self):
        row = self.tblAcute.currentIndex().row()
        diagnosisId = self.modelAcute.getDiagnosisId(row)
        self.setEventFilterByDiagnosis(diagnosisId)


    @pyqtSignature('')
    def on_actAcuteChangeDiagnosis_triggered(self):
        row = self.tblAcute.currentIndex().row()
        diagnosisId = self.modelAcute.getDiagnosisId(row)
        self.changeDiagnosis(diagnosisId)


    @pyqtSignature('')
    def on_actTempInvalidFind_triggered(self):
        row = self.tblTempInvalid.currentIndex().row()
        tempInvalidId = self.modelTempInvalid.getTempInvalidId(row) if row>=0 else None
        if tempInvalidId:
            db = QtGui.qApp.db
            record = db.getRecord('TempInvalid', 'begDate, endDate', tempInvalidId)
            if record:
                begDate = forceDate(record.value('begDate'))
                endDate = forceDate(record.value('endDate'))
                tableEvent = db.table('Event')
                cond = [tableEvent['execDate'].ge(begDate),
                        tableEvent['execDate'].lt(endDate.addDays(1)),
                        tableEvent['deleted'].eq(0),
                        tableEvent['client_id'].eq(self.clientId),
                       ]
                eventRecord = db.getRecordEx(tableEvent, 'id', cond, 'execDate DESC')
                if eventRecord:
                    eventId = forceRef(eventRecord.value('id'))
                    QtGui.qApp.findEvent(eventId)
            self.updateTables()


    @pyqtSignature('')
    def on_actTempInvalidDelete_triggered(self):
        row = self.tblTempInvalid.currentIndex().row()
        tempInvalidId = self.modelTempInvalid.getTempInvalidId(row) if row>=0 else None
        if getRightEditTempInvalid(tempInvalidId):
            if QtGui.QMessageBox.question(self,
                            u'Удаление документа', u'Вы действительно хотите удалить документ?',
                            QtGui.QMessageBox.Yes|QtGui.QMessageBox.No,
                            QtGui.QMessageBox.No) == QtGui.QMessageBox.Yes:
                    QtGui.qApp.call(self, deleteTempInvalid, (self, tempInvalidId,))
                    self.updateTables()

#
# #####################################################################
#

class CChronicalModel(CInDocTableModel):
    """Модель данных для раздела 'Хронические заболевания' панели ЛУД"""
    
    def __init__(self, parent, characterId):
        CInDocTableModel.__init__(self, 'Diagnosis', 'id', 'client_id', parent)
        self.characterId = characterId
        self.dtidBase = parent.dtidBase
        self.dtidAcomp = parent.dtidAcomp
        self.dtidModified = parent.dtidModified
        self._tooltipCache = {}

        self.addCol(CInDocTableCol(u'Шифр', 'composedCode', 80))
        if QtGui.qApp.defaultMorphologyMKBIsVisible():
            self.addCol(CInDocTableCol(u'Морф.', 'morphologyMKB', 50))
        if QtGui.qApp.isExSubclassMKBVisible():
            self.addCol(CInDocTableCol(u'РСК', 'exSubclassMKB', 50))
        self.addCol(CDateInDocTableCol(u'Установлен', 'setDate', 80))
        self.addCol(CDateInDocTableCol(u'Последнее', 'endDate', 80))
        self.addCol(CEnumInDocTableCol(u'Д.Н.', 'observed', 30, [u'Нет', u'Да']))
        self.addCol(CDateInDocTableCol(u'Поставлен на учет', 'dispanserBegDate', 80))
        self.addCol(CInDocTableCol(u'Врач по ДН', 'name', 140))
        self.addCol(CInDocTableCol(u'TNM', 'TNMSFixed', 60))
        for col in self._cols:
            col.setReadOnly(True)
            col.setSortable(True)
        self.addHiddenCol('id')
        self.addHiddenCol('MKB')
        self.addHiddenCol('MKBEx')
        self.addHiddenCol('mod_id')
        self.addHiddenCol('diagnosisType_id')
        self.addHiddenCol('dispanser_id')
        self.limitDate = False


    def data(self, index, role=Qt.DisplayRole):
        col = index.column()
        row = index.row()
        if not (0 <= row < len(self._items)):
            return QVariant()

        record = self._items[row]

        if role in (Qt.DisplayRole, Qt.EditRole, Qt.StatusTipRole, Qt.TextAlignmentRole, Qt.CheckStateRole, Qt.ForegroundRole):
            return CInDocTableModel.data(self, index, role)

        if role == Qt.FontRole:
            f = QtGui.QFont()
            isAccomp = bool(forceRef(record.value('diagnosisType_id')) != self.dtidBase)
            isModified = forceBool(record.value('mod_id')) or (forceRef(record.value('diagnosisType_id')) == self.dtidModified)
            if isAccomp:
                f.setItalic(True)
            if isModified:
                f.setStrikeOut(True)

            if QtGui.qApp.isDockDiagnosisAnalyzeSurveillance():
                if forceBool(record.value('isAnalyzeSurveillanceMKB')):
                    f.setBold(True)
                if forceBool(record.value('isAnalyzeSurveillancePeriod')):
                    f.setBold(True)
                    f.setItalic(True)
            return QVariant(f)

        if role == Qt.ToolTipRole:
            if col == 0:
                key = forceRef(record.value('id'))
                tip = self._tooltipCache.get(key)
                if tip is None:
                    MKB = forceString(record.value('MKB')) or ''
                    MKBEx = forceString(record.value('MKBEx')) or ''
                    tip = calcMKBToolTip(MKB, MKBEx)
                    self._tooltipCache[key] = tip
                return QVariant(tip)

        return QVariant()


    def loadData(self, clientId, showAccomp, showModified):
        self._items = []
        MKBProps = {}
        self._tooltipCache = {}
        
        if not clientId:
            self.reset()
            return

        db = QtGui.qApp.db
        tableDiagnosis = db.table('Diagnosis')
        tableDispanser = db.table('rbDispanser')
        tablePersonWithSpeciality = db.table('vrbPersonWithSpeciality')
        table = tableDiagnosis.leftJoin(tableDispanser, tableDispanser['id'].eq(tableDiagnosis['dispanser_id']))
        table = table.leftJoin(tablePersonWithSpeciality, tablePersonWithSpeciality['id'].eq(tableDiagnosis['dispanserPerson_id']))

        cols = [
            tableDiagnosis['id'],
            u'IF(Diagnosis.`MKBEx` <> "", CONCAT( Diagnosis.`MKB`, "+", Diagnosis.`MKBEx`), Diagnosis.`MKB`) as composedCode',
            tableDiagnosis['MKB'],
            tableDiagnosis['MKBEx'],
            tableDiagnosis['morphologyMKB'],
            tableDiagnosis['setDate'],
            tableDiagnosis['endDate'],
            tableDispanser['observed'],
            tableDiagnosis['mod_id'],
            tableDiagnosis['diagnosisType_id'],
            tableDiagnosis['character_id'],
            tableDiagnosis['dispanserBegDate'],
            u'IF(observed > 0, vrbPersonWithSpeciality.`name`, "") as name',
            tableDiagnosis['exSubclassMKB'],
            tableDiagnosis['dispanser_id'],
            u"""CASE
                WHEN TNMS LIKE 'p%' THEN TNMS
                WHEN TNMS LIKE 'c%' AND TNMS LIKE '% p%' THEN SUBSTRING(TNMS, LOCATE(' p', TNMS) + 1)
                ELSE TNMS
            END AS TNMSFixed""",
            u'False as isAnalyzeSurveillanceMKB',
            u'False as isAnalyzeSurveillancePeriod'
        ]

        cond = [
            tableDiagnosis['client_id'].eq(clientId),
            tableDiagnosis['character_id'].eq(self.characterId),
            tableDiagnosis['deleted'].eq(0),
            '''EXISTS(SELECT Diagnostic.id
                      FROM Diagnostic
                      LEFT JOIN Event ON Event.id = Diagnostic.event_id
                      WHERE Diagnostic.diagnosis_id = Diagnosis.id
                        AND Diagnostic.deleted = 0
                        AND Event.deleted = 0)'''
        ]

        dtIdList = [self.dtidBase]
        if showAccomp:
            dtIdList.append(self.dtidAcomp)
        if showModified:
            dtIdList.append(self.dtidModified)
        cond.append(tableDiagnosis['diagnosisType_id'].inlist(dtIdList))
        if not showModified:
            cond.append(tableDiagnosis['mod_id'].isNull())

        self._items = db.getRecordList(table, cols, cond, tableDiagnosis['endDate'].name() + ' DESC')
        for item in self._items:
            if forceString(item.value('MKB')):
                MKBProps[forceString(item.value('MKB'))] = [0, True]
        if QtGui.qApp.isDockDiagnosisAnalyzeSurveillance():
            tableMKB = db.table('MKB')
            cols = [tableMKB['DiagID'], tableMKB['requiresFillingDispanser']]
            where = [tableMKB['DiagID'].inlist(MKBProps.keys())]
            recs = db.getRecordList(tableMKB, cols, where)
            for rec in recs:
                val, ok = rec.value('requiresFillingDispanser').toInt()
                if ok:
                    MKBProps[forceString(rec.value('DiagID'))][0] = val

            tableProphylaxis = db.table('ProphylaxisPlanning')
            cols = [tableProphylaxis['id'], tableProphylaxis['endDate'], tableProphylaxis['MKB'], tableProphylaxis['parent_id']]
            client = tableProphylaxis['client_id'].eq(clientId)
            MKBlist = tableProphylaxis['MKB'].inlist(MKBProps.keys())
            deleted = tableProphylaxis['deleted'].eq(0)
            where = db.joinAnd([client, MKBlist, deleted])
            recs = db.getRecordList(tableProphylaxis, cols, where)

            tmprecords = {}
            for rec in recs:
                if rec.isNull('parent_id'):
                    tmprecords[forceInt(rec.value('id'))] = rec

            for rec in recs:
                parentId = forceInt(rec.value('parent_id'))
                parent = tmprecords.get(parentId)
                if parent:
                    oldDate = forceDate(parent.value('endDate'))
                    newDate = forceDate(rec.value('endDate'))
                    if newDate > oldDate:
                        tmprecords[parentId].setValue('endDate', newDate)

            currentDate = QDate.currentDate()
            for pid in tmprecords:
                rec = tmprecords[pid]
                date = forceDate(rec.value('endDate'))
                if date.isNull() or currentDate > date:
                    MKBProps[forceString(rec.value('MKB'))][1] = True
                else:
                    MKBProps[forceString(rec.value('MKB'))][1] = False

            for proxy in self._items:
                mkb = forceString(proxy.value('MKB'))
                prop = MKBProps.get(mkb, [0, True])
                isDispIdEmpty = (forceString(proxy.value('dispanser_id')) == '0')
                proxy.setValue('isAnalyzeSurveillanceMKB', toVariant((isDispIdEmpty and bool(prop[0]))))
                isDispancerId = True if (forceString(proxy.value('dispanser_id')) in ('1', '2')) else False
                proxy.setValue('isAnalyzeSurveillancePeriod', toVariant((isDispancerId) and prop[1]))
        self.reset()


    def getDiagnosisId(self, row):
        if 0 <= row < len(self._items):
            return forceRef(self._items[row].value('id'))
        return None


    def sort(self, column, order=Qt.AscendingOrder):
        col = self._cols[column]
        self._items.sort(key=lambda item: col.toSortString(item.value(col.fieldName()), item), reverse=(order==Qt.DescendingOrder))
        self.emitRowsChanged(0, len(self._items) - 1)


class CAcuteModel(CChronicalModel):
    """Модель данных для раздела 'Острые заболевания' панели ЛУД"""
    
    def __init__(self, parent, characterId):
        CChronicalModel.__init__(self, parent, characterId)
        self._cols = []
        self._hiddenCols = []
        self._tooltipCache = {}
        self.addCol(CInDocTableCol(u'Шифр', 'composedCode', 80))
        self.addCol(CDateInDocTableCol(u'Начало', 'setDate', 80))
        self.addCol(CDateInDocTableCol(u'Окончание', 'endDate', 80))
        self.addCol(CEnumInDocTableCol(u'Д.Н.', 'observed', 30, [u'Нет', u'Да']))
        self.addCol(CDateInDocTableCol(u'Поставлен на учет', 'dispanserBegDate', 80))
        self.addCol(CInDocTableCol(u'Врач по ДН', 'name', 140))
        for col in self._cols:
            col.setReadOnly(True)
            col.setSortable(True)
        self.addHiddenCol('id')
        self.addHiddenCol('MKB')
        self.addHiddenCol('MKBEx')
        self.addHiddenCol('mod_id')
        self.addHiddenCol('diagnosisType_id')
        self.addHiddenCol('dispanser_id')
        self.limitDate = False


    def data(self, index, role=Qt.DisplayRole):
        row = index.row()
        col = index.column()

        if role in (Qt.DisplayRole, Qt.EditRole, Qt.StatusTipRole,
                    Qt.TextAlignmentRole, Qt.CheckStateRole, Qt.ForegroundRole):
            return CInDocTableModel.data(self, index, role)

        if role == Qt.FontRole:
            if 0 <= row < len(self._items):
                rec = self._items[row]
                font = QtGui.QFont()
                diagTypeId = forceRef(rec.value('diagnosisType_id'))
                isAccomp = diagTypeId != self.dtidBase
                isModified = forceBool(rec.value('mod_id')) or diagTypeId == self.dtidModified
                if isAccomp:
                    font.setItalic(True)
                if isModified:
                    font.setStrikeOut(True)
                return QVariant(font)
            return QVariant()

        if role == Qt.ToolTipRole:
            if col == 0:
                record = self._items[row]
                key = forceRef(record.value('id'))
                tip = self._tooltipCache.get(key)
                if tip is None:
                    MKB = forceString(record.value('MKB')) or ''
                    MKBEx = forceString(record.value('MKBEx')) or ''
                    tip = calcMKBToolTip(MKB, MKBEx)
                    self._tooltipCache[key] = tip
                return QVariant(tip)

        return QVariant()


class CChronicalPreliminaryModel(CInDocTableModel):
    """Модель данных для раздела 'Предварительные диагнозы'"""

    def __init__(self, parent, characterId):
        CInDocTableModel.__init__(self, 'Diagnosis', 'id', 'client_id', parent)
        self.characterId = characterId
        self._tooltipCache = {}

        self.dtidModified = parent.dtidModified
        self.dtidPreliminary = parent.dtidPreliminary
        self.dtidConcomitant = parent.dtidConcomitant

        self.addCol(CInDocTableCol(u'Шифр', 'composedCode', 120))
        if QtGui.qApp.defaultMorphologyMKBIsVisible():
            self.addCol(CInDocTableCol(u'Морф.', 'morphologyMKB', 50))
        if QtGui.qApp.isExSubclassMKBVisible():
            self.addCol(CInDocTableCol(u'РСК', 'exSubclassMKB', 50))
        self.addCol(CDateInDocTableCol(u'Установлен', 'setDate', 80))
        self.addCol(CDateInDocTableCol(u'Последнее', 'endDate', 80))
        self.addCol(CInDocTableCol(u'Врач', 'name', 140))
        self.addCol(CInDocTableCol(u'TNM', 'TNMSFixed', 60))
        for col in self._cols:
            col.setReadOnly(True)
            col.setSortable(True)
        self.addHiddenCol('id')
        self.addHiddenCol('MKB')
        self.addHiddenCol('MKBEx')
        self.addHiddenCol('mod_id')
        self.addHiddenCol('diagnosisType_id')
        self.addHiddenCol('character_id')
        self.addHiddenCol('exSubclassMKB')
        self.addHiddenCol('dispanser_id')
        self.limitDate = False


    def data(self, index, role=Qt.DisplayRole):
        if role in (Qt.DisplayRole, Qt.EditRole, Qt.StatusTipRole,
                    Qt.TextAlignmentRole, Qt.CheckStateRole, Qt.ForegroundRole):
            return CInDocTableModel.data(self, index, role)

        row = index.row()
        if not (0 <= row < len(self._items)):
            return QVariant()
        record = self._items[row]

        if role == Qt.FontRole:
            f = QtGui.QFont()
            diagTypeId = forceRef(record.value('diagnosisType_id'))
            dtIdList = [self.dtidPreliminary]
            isAccomp = (diagTypeId not in dtIdList and diagTypeId != self.dtidConcomitant)
            isModified = forceBool(record.value('mod_id')) or (diagTypeId == self.dtidModified)
            if isAccomp:
                f.setItalic(True)
            if isModified:
                f.setStrikeOut(True)
            return QVariant(f)

        if role == Qt.ToolTipRole:
            if index.column() == 0:
                key = forceRef(record.value('id'))
                tip = self._tooltipCache.get(key)
                if tip is None:
                    MKB = forceString(record.value('MKB')) or ''
                    MKBEx = forceString(record.value('MKBEx')) or ''
                    tip = calcMKBToolTip(MKB, MKBEx)
                    self._tooltipCache[key] = tip
                return QVariant(tip)

        return QVariant()

    def loadData(self, clientId, showAccomp):
        self._tooltipCache = {}
        if not clientId:
            self.setItems([])
            return

        db = QtGui.qApp.db
        tableDiagnosis = db.table('Diagnosis')
        tablePersonWithSpeciality = db.table('vrbPersonWithSpeciality')
        table = tableDiagnosis.leftJoin(tablePersonWithSpeciality, tablePersonWithSpeciality['id'].eq(tableDiagnosis['person_id']))

        cols = [
            tableDiagnosis['id'],
            u'IF(Diagnosis.`MKBEx` <> "", CONCAT( Diagnosis.`MKB`, "+", Diagnosis.`MKBEx`), Diagnosis.`MKB`) as composedCode',
            tableDiagnosis['MKB'],
            tableDiagnosis['MKBEx'],
            tableDiagnosis['morphologyMKB'],
            tableDiagnosis['setDate'],
            tableDiagnosis['endDate'],
            tablePersonWithSpeciality['name'],
            tableDiagnosis['mod_id'],
            tableDiagnosis['diagnosisType_id'],
            tableDiagnosis['character_id'],
            tableDiagnosis['exSubclassMKB'],
            tableDiagnosis['dispanser_id'],
            u"""CASE
                WHEN TNMS LIKE 'p%' THEN TNMS
                WHEN TNMS LIKE 'c%' AND TNMS LIKE '% p%' THEN SUBSTRING(TNMS, LOCATE(' p', TNMS) + 1)
                ELSE TNMS
            END AS TNMSFixed"""
        ]

        cond = [
            tableDiagnosis['client_id'].eq(clientId),
            tableDiagnosis['character_id'].eq(self.characterId),
            tableDiagnosis['deleted'].eq(0),
            '''EXISTS(SELECT Diagnostic.id
                      FROM Diagnostic
                      LEFT JOIN Event ON Event.id = Diagnostic.event_id
                      WHERE Diagnostic.diagnosis_id = Diagnosis.id
                        AND Diagnostic.deleted = 0
                        AND Event.deleted = 0)'''
        ]

        dtIdList = [self.dtidPreliminary]
        if showAccomp:
            dtIdList.append(self.dtidConcomitant)

        cond.append(tableDiagnosis['diagnosisType_id'].inlist(dtIdList))
        cond.append(tableDiagnosis['mod_id'].isNull())
        self._items = db.getRecordList(table, cols, cond, tableDiagnosis['endDate'].name() + ' DESC')
        self.reset()


    def getDiagnosisId(self, row):
        if 0 <= row < len(self._items):
            return forceRef(self._items[row].value('id'))
        return None


    def sort(self, column, order=Qt.AscendingOrder):
        col = self._cols[column]
        self._items.sort(key=lambda item: col.toSortString(item.value(col.fieldName()), item), reverse=(order==Qt.DescendingOrder))
        self.emitRowsChanged(0, len(self._items) - 1)


class CAcutePreliminaryModel(CChronicalPreliminaryModel):

    def __init__(self, parent, characterId):
        CChronicalPreliminaryModel.__init__(self, parent, characterId)
        self._cols = []
        self._hiddenCols = []
        self._tooltipCache = {}
        self.addCol(CInDocTableCol(u'Шифр', 'composedCode', 120))
        self.addCol(CDateInDocTableCol(u'Начало', 'setDate', 80))
        self.addCol(CDateInDocTableCol(u'Окончание', 'endDate', 80))
        self.addCol(CInDocTableCol(u'Врач', 'name', 140))
        for col in self._cols:
            col.setReadOnly(True)
            col.setSortable(True)
        self.addHiddenCol('id')
        self.addHiddenCol('MKB')
        self.addHiddenCol('MKBEx')
        self.addHiddenCol('mod_id')
        self.addHiddenCol('diagnosisType_id')
        self.addHiddenCol('character_id')
        self.addHiddenCol('exSubclassMKB')
        self.addHiddenCol('dispanser_id')
        self.limitDate = False


class CFactorModel(CInDocTableModel):
    
    def __init__(self, parent):
        self._tooltipCache = {}
        CInDocTableModel.__init__(self, 'Diagnosis', 'id', 'client_id', parent)
        self.addCol(CInDocTableCol(u'Шифр', 'MKB', 120))
        self.addCol(CDateInDocTableCol(u'Дата', 'setDate', 80))
        self.addCol(CInDocTableCol(u'Врач', 'name', 160))
        self.addHiddenCol('id')
        for col in self._cols:
            col.setReadOnly(True)
            col.setSortable(True)


    def data(self, index, role=Qt.DisplayRole):
        if role in (Qt.DisplayRole, Qt.EditRole, Qt.StatusTipRole,
                    Qt.TextAlignmentRole, Qt.CheckStateRole, Qt.ForegroundRole):
            return CInDocTableModel.data(self, index, role)

        row = index.row()
        if not (0 <= row < len(self._items)):
            return QVariant()

        record = self._items[row]
        if role == Qt.ToolTipRole:
            if index.column() == 0:
                key = forceRef(record.value('id'))
                tip = self._tooltipCache.get(key)
                if tip is None:
                    MKB = forceString(record.value('MKB')) or ''
                    MKBEx = forceString(record.value('MKBEx')) or ''
                    tip = calcMKBToolTip(MKB, MKBEx)
                    self._tooltipCache[key] = tip
                return QVariant(tip)
        return QVariant()


    def loadData(self, clientId, filterSpeciality=None, filterBlockMKB=None, codeBlockMKB=None):
        self._tooltipCache = {}
        if not clientId:
            self.setItems([])
            return

        db = QtGui.qApp.db
        tableDiagnosis = db.table('Diagnosis')
        tablePersonWithSpeciality = db.table('vrbPersonWithSpeciality')
        table = tableDiagnosis.leftJoin(tablePersonWithSpeciality, tablePersonWithSpeciality['id'].eq(tableDiagnosis['person_id']))
        cols = [
            tableDiagnosis['id'],
            tableDiagnosis['MKB'],
            tableDiagnosis['setDate'],
            tablePersonWithSpeciality['name']
        ]
        cond = [
            tableDiagnosis['client_id'].eq(clientId),
            tableDiagnosis['character_id'].isNull(),
            tableDiagnosis['mod_id'].isNull(),
            '''EXISTS(SELECT Diagnostic.id
                      FROM Diagnostic
                      LEFT JOIN Event ON Event.id = Diagnostic.event_id
                      WHERE Diagnostic.diagnosis_id = Diagnosis.id 
                        AND Diagnostic.deleted = 0
                        AND Event.deleted = 0)'''
        ]

        if filterSpeciality:
            cond.append(tablePersonWithSpeciality['speciality_id'].eq(filterSpeciality))

        if filterBlockMKB and codeBlockMKB:
            queryBlockMKB = re.compile(r"""\s*\(\s*([A-Z][0-9.]+)\s*-\s*([A-Z][0-9.]+)\s*\)\s*""",  re.IGNORECASE)
            m = re.match(queryBlockMKB, codeBlockMKB)
            if m and len(m.groups()) == 2:
                minValueBlockMKB = m.group(1)
                maxValueBlockMKB = m.group(2)
                cond.append(tableDiagnosis['MKB'].ge(minValueBlockMKB))
                cond.append(tableDiagnosis['MKB'].le(maxValueBlockMKB))

        try:
            order = tableDiagnosis['endDate'].name() + ' DESC'
        except Exception:
            order = tableDiagnosis['setDate'].name() + ' DESC'

        self._items = db.getRecordList(table, cols, cond, order)
        self.reset()


    def sort(self, column, order=Qt.AscendingOrder):
        col = self._cols[column]
        self._items.sort(key=lambda item: col.toSortString(item.value(col.fieldName()), item), reverse=(order==Qt.DescendingOrder))
        self.emitRowsChanged(0, len(self._items) - 1)


def getLimitDate():
    today = QDate.currentDate()
    return min([today.addMonths(-1), QDate(today.year(), 1, 1)])


class CTempInvalidModel(CInDocTableModel):

    def __init__(self, parent, type_):
        CInDocTableModel.__init__(self, 'TempInvalid', 'id', 'client_id', parent)
        self.type_ = type_
        self.addCol(CInDocTableCol(u'Шифр', 'composedCode', 140))
        self.addCol(CDateInDocTableCol(u'Начало', 'begDate', 90))
        self.addCol(CDateInDocTableCol(u'Конец', 'endDate', 90))
        self.addCol(CInDocTableCol(u'Состояние', 'state', 120))

        for col in self._cols:
            col.setReadOnly(True)
            col.setSortable(True)

        self.addHiddenCol('id')
        self._tooltipCache = {}


    def data(self, index, role=Qt.DisplayRole):
        if role in (Qt.DisplayRole, Qt.EditRole, Qt.StatusTipRole,
                    Qt.TextAlignmentRole, Qt.CheckStateRole, Qt.ForegroundRole):
            return CInDocTableModel.data(self, index, role)

        row = index.row()
        if not (0 <= row < len(self._items)):
            return QVariant()
        record = self._items[row]

        if role == Qt.ToolTipRole and index.column() == 0:
            key = forceRef(record.value('id'))
            tip = self._tooltipCache.get(key)
            if tip is None:
                MKB = forceString(record.value('MKB')) or ''
                MKBEx = forceString(record.value('MKBEx')) or ''
                tip = calcMKBToolTip(MKB, MKBEx)
                self._tooltipCache[key] = tip
            return QVariant(tip)

        return QVariant()

    def loadData(self, clientId):
        self._tooltipCache = {}
        if not clientId:
            self.setItems([])
            return

        db = QtGui.qApp.db
        table = db.table('TempInvalid')
        tableDiagnosis = db.table('Diagnosis')

        cond = [
            table['deleted'].eq(0),
            table['client_id'].eq(clientId),
            table['type'].eq(self.type_),
            '''EXISTS(SELECT Diagnostic.id
                      FROM Diagnostic
                      LEFT JOIN Event ON Event.id = Diagnostic.event_id
                      WHERE Diagnostic.diagnosis_id = Diagnosis.id
                        AND Diagnostic.deleted = 0
                        AND Event.deleted = 0)'''
        ]

        cols = [
            table['id'],
            u'IF(Diagnosis.`MKBEx` <> "", CONCAT( Diagnosis.`MKB`, "+", Diagnosis.`MKBEx`), Diagnosis.`MKB`) as composedCode',
            table['begDate'],
            table['endDate'],
            table['state']
        ]

        queryTable = table.leftJoin(tableDiagnosis, db.joinAnd([tableDiagnosis['id'].eq(table['diagnosis_id']),
                                                                tableDiagnosis['deleted'].eq(0)]))

        self._items = db.getRecordList(queryTable, cols, cond, 'endDate DESC')
        for record in self._items:
            state = forceInt(record.value('state'))
            stateText = CTempInvalidState.text(state)
            record.setValue('state', stateText)
        self.reset()


    def getTempInvalidId(self, row):
        if 0 <= row < len(self._items):
            return forceRef(self._items[row].value('id'))
        return None


    def sort(self, column, order=Qt.AscendingOrder):
        col = self._cols[column]
        self._items.sort(key=lambda item: col.toSortString(item.value(col.fieldName()), item), reverse=(order==Qt.DescendingOrder))
        self.emitRowsChanged(0, len(self._items) - 1)

## ######################################################################

class CDisabilityModel(CInDocTableModel):

    def __init__(self, parent, type_):
        CInDocTableModel.__init__(self, 'TempInvalid', 'id', 'client_id', parent)
        self.type_ = type_
        self.addCol(CInDocTableCol(u'Тип', 'typeLabel', 180))
        self.addCol(CDateInDocTableCol(u'Начало', 'begDate', 90))
        self.addCol(CDateInDocTableCol(u'Конец', 'endDate', 90))
        self.addCol(CInDocTableCol(u'Режим', 'regimeName',120))
        self.addCol(CInDocTableCol(u'Статус', 'state',120))
        for col in self._cols:
            col.setReadOnly(True)
            col.setSortable(True)

        self.addHiddenCol('id')
        self._tooltipCache = {}


    def data(self, index, role=Qt.DisplayRole):
        if role in (Qt.DisplayRole, Qt.EditRole, Qt.StatusTipRole,
                    Qt.TextAlignmentRole, Qt.CheckStateRole, Qt.ForegroundRole):
            return CInDocTableModel.data(self, index, role)

        row = index.row()
        if not (0 <= row < len(self._items)):
            return QVariant()

        record = self._items[row]
        if role == Qt.ToolTipRole and index.column() == 0:
            key = forceRef(record.value('id'))
            tip = self._tooltipCache.get(key)
            if tip is None:
                docCode = forceString(record.value('docCode')) or ''
                regimeCode = forceString(record.value('regimeCode')) or ''
                docName = forceString(record.value('docName')) or ''
                regimeName = forceString(record.value('regimeName')) or ''
                label = (docCode + ' - ' + regimeCode).strip(' -')
                tip = u'{}: {} - {}'.format(label, docName, regimeName)
                self._tooltipCache[key] = tip
            return QVariant(tip)
        return QVariant()


    def loadData(self, clientId):
        self._tooltipCache = {}
        if not clientId:
            self.setItems([])
            return

        db = QtGui.qApp.db
        table = db.table('TempInvalid')
        tableInvalidPeriod = db.table('TempInvalid_Period')
        tableInvalidRegime = db.table('rbTempInvalidRegime')
        tableTempInvalidDocument = db.table('rbTempInvalidDocument')

        cond = [
            table['deleted'].eq(0),
            table['client_id'].eq(clientId),
            table['type'].eq(self.type_),
            table['endDate'].eq(tableInvalidPeriod['endDate'])
        ]

        cols = [
            table['id'],
            "CONCAT(rbTempInvalidRegime.code, ' - ', rbTempInvalidDocument.code) as typeLabel",
            table['begDate'],
            table['endDate'],
            table['state'],
            tableInvalidRegime['name'].alias('regimeName')
        ]

        queryTable = tableInvalidPeriod.leftJoin(table, table['id'].eq(tableInvalidPeriod['master_id']))
        queryTable = queryTable.leftJoin(tableInvalidRegime, tableInvalidRegime['id'].eq(tableInvalidPeriod['regime_id']))
        queryTable = queryTable.leftJoin(tableTempInvalidDocument, tableTempInvalidDocument['id'].eq(table['doctype_id']))

        self._items =db.getRecordList(queryTable, cols, cond, 'endDate DESC')
        for rec in self._items:
            state = forceInt(rec.value('state'))
            stateText = CTempInvalidState.text(state)
            rec.setValue('state', stateText)
        self.reset()


    def sort(self, column, order=Qt.AscendingOrder):
        col = self._cols[column]
        self._items.sort(key=lambda item: col.toSortString(item.value(col.fieldName()), item), reverse=(order==Qt.DescendingOrder))
        self.emitRowsChanged(0, len(self._items) - 1)


class CAllergyBoxModel(CInDocTableModel):

    def __init__(self, parent):
        CInDocTableModel.__init__(self, 'ClientAllergy', 'id', 'client_id', parent)

        self.addCol(CInDocTableCol(u'Наименование вещества', 'nameSubstance', 220))
        self.addCol(CDateInDocTableCol(u'Дата установления', 'createDate', 100))
        self.addCol(CEnumInDocTableCol(u'Степень', 'power', 120, [u'0 - не известно', u'1 - малая', u'2 - средняя', u'3 - высокая', u'4 - строгая']))

        for col in self._cols:
            col.setReadOnly(True)
            col.setSortable(True)

        self.addHiddenCol('id')
        self._tooltipCache = {}


    def data(self, index, role=Qt.DisplayRole):
        if role in (Qt.DisplayRole, Qt.EditRole, Qt.StatusTipRole,
                    Qt.TextAlignmentRole, Qt.CheckStateRole, Qt.ForegroundRole):
            return CInDocTableModel.data(self, index, role)

        row = index.row()
        if not (0 <= row < len(self._items)):
            return QVariant()

        record = self._items[row]

        if role == Qt.ToolTipRole and index.column() == 0:
            key = forceRef(record.value('id'))
            tip = self._tooltipCache.get(key)
            if tip is None:
                tip = forceString(record.value('nameSubstance')) or u''
                self._tooltipCache[key] = tip
            return QVariant(tip)

        return QVariant()

    def loadData(self, clientId):
        self._tooltipCache = {}

        if not clientId:
            self.setItems([])
            return

        db = QtGui.qApp.db
        table = db.table('ClientAllergy')

        cols = [table['id'],
                table['nameSubstance'],
                table['createDate'],
                table['power']]

        cond = [table['client_id'].eq(clientId)]

        self._items = db.getRecordList(table, cols, cond)
        self.reset()


    def sort(self, column, order=Qt.AscendingOrder):
        col = self._cols[column]
        self._items.sort(key=lambda item: col.toSortString(item.value(col.fieldName()), item), reverse=(order==Qt.DescendingOrder))
        self.emitRowsChanged(0, len(self._items) - 1)


class CIntoleranceMedicamentBoxModel(CTableModel):
    def __init__(self, parent):
        powerNames = (u'0 - не известно', u'1 - малая', u'2 - средняя', u'3 - высокая', u'4 - строгая')
        cols = [
            CRefBookCol(u'Наименование медикамента', ['activeSubstance_id'], 'rbNomenclatureActiveSubstance', 40),
            CDateCol(u'Дата установления', ['createDate'], 20),
            CEnumCol(u'Степень', ['power'], powerNames, 20),
        ]
        CTableModel.__init__(self, parent, cols, 'ClientIntoleranceMedicament')


    def loadData(self, clientId):
        db = QtGui.qApp.db
        table = db.table('ClientIntoleranceMedicament')
        cond = [
            table['deleted'].eq(0),
            table['client_id'].eq(clientId),
        ]
        self.setIdList(db.getIdList(table, 'id', cond))


    def sort(self, column, order=Qt.AscendingOrder):
        self.idList().sort(key=lambda recordId: self.getRecordValueById(column, recordId), reverse=order)
        self.reset()


    def getRecordValueById(self, column, recordId):
        if column >= 0 and recordId:
            col = self._cols[column]
            if col:
                record = self.getRecordById(recordId)
                if record:
                    value = record.value(col.fields()[0])
                    if isinstance(value, QVariant) and not value.isNull():
                        t = value.type()
                        if t == QVariant.Date:
                            return value.toDate()
                        if t == QVariant.DateTime:
                            return value.toDateTime()
                        if t == QVariant.Time:
                            return value.toTime()
                        
                    value = forceString(value)
                    if value and isinstance(value, (QString, str, unicode)):
                        if isinstance(value, basestring):
                            return value.lower()
                        elif isinstance(value, QString):
                            return unicode(value).lower()
                    return value
        return None


def calcMKBToolTip(MKB, MKBEx=''):
    result = []
    if MKB:
        result.append(MKB+': '+getMKBName(MKB))
    if MKBEx:
        result.append(MKBEx+': '+getMKBName(MKBEx))
    return u'\n'.join(result)
