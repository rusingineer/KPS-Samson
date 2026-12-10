# -*- coding: utf-8 -*-
#############################################################################
##
## Copyright (C) 2006-2012 Chuk&Gek and Vista Software. All rights reserved.
## Copyright (C) 2012-2025 SAMSON Group. All rights reserved.
##
#############################################################################
##
## Это программа является свободным программным обеспечением.
## Вы можете использовать, распространять и/или модифицировать её согласно
## условиям GNU GPL версии 3 или любой более поздней версии.
##
#############################################################################
##
##
## TODO:
##  1) перенести в RefBooks или (Orgs?)
##  2) переименовать в RBServiceComboBox.py

from PyQt4 import QtGui
from PyQt4.QtCore import Qt, SIGNAL, pyqtSignature, QAbstractTableModel, QDate, QEvent, QVariant, QDateTime, QString
from PyQt4.QtGui import QFont

from library.Pacs.RestToolbox import delete
from library.crbcombobox import CRBComboBox, CRBSelectionModel, CRBModel, CRBModelData, CRBPopupView, CRBModelDataCache, getRBCheckSum
from library.Utils import addDots, addDotsEx, forceDate, forceRef, forceString, forceStringEx, toVariant, trim, forceInt
from library.InDocTable import CRBInDocTableCol
from library.adjustPopup import adjustPopupToWidget

from RefBooks.Service.ServiceModifier import parseServiceFilter

from Ui_RBServiceComboBoxPopup import Ui_RBServiceComboBoxPopup


class CRBServiceComboBoxPopup(QtGui.QFrame, Ui_RBServiceComboBoxPopup):
    __pyqtSignals__ = ('serviceSelected(int)',
                      )
    def __init__(self, parent, popupView=None):
        QtGui.QFrame.__init__(self, parent, Qt.Popup)
        self.setupUi(self)
        self._parent = parent
        self._filier   = parent._filier
        self.tblService = popupView
        self.verticalLayout_2.addWidget(self.tblService)
        self.tblService.setSizePolicy(QtGui.QSizePolicy(QtGui.QSizePolicy.Expanding, QtGui.QSizePolicy.Expanding))


        # self._model = parent._model
        # self._selectionModel = CRBSelectionModel(self._model)
        # self._model.showFields = CRBComboBox.showCodeAndName
        # self.tblService.setModel(self._model)
        self.tblService.doubleClicked.connect(self.on_table_doubleClicked)
        # self.tblService.clicked.connect(self.on_tblService_clicked)
        self._addNone      = True
        self._staticFilter = None
        self._order        = ''
        self.id            = None
        self.filterByCode  = None
        self._filier       = ''
        # self.tblService.setSelectionModel(self._selectionModel)
        # self.tblService.setSelectionBehavior(QtGui.QAbstractItemView.SelectRows)

        self.table = QtGui.qApp.db.table('rbService')
        self.cmbGroup.setTable('rbServiceGroup')
        self.cmbGroup.setFilter(order='code')
        self.cmbSection.setTable('rbServiceSection')
        self.cmbSection.setFilter(order='id')
        self.cmbType.setTable('rbServiceType')
        self.cmbClass.setTable('rbServiceClass')
        self.edtRBServiceBegDate.canBeEmpty(True)
        self.edtRBServiceEndDate.canBeEmpty(True)
        self.edtBegCreateDate.canBeEmpty(True)
        self.edtEndCreateDate.canBeEmpty(True)
        self.edtCode.setFocus(Qt.ShortcutFocusReason)
        self.resetEdits()
        self.cmbGroup.installEventFilter(self)
        self.cmbSection.installEventFilter(self)
        self.cmbType.installEventFilter(self)
        self.cmbClass.installEventFilter(self)
        self.edtCode.installEventFilter(self)
        self.edtName.installEventFilter(self)
        self.edtNote.installEventFilter(self)
        self.edtId.installEventFilter(self)
        self.edtInfis.installEventFilter(self)
        self.edtRBServiceBegDate.installEventFilter(self)
        self.edtRBServiceEndDate.installEventFilter(self)
        self.edtBegCreateDate.installEventFilter(self)
        self.edtEndCreateDate.installEventFilter(self)
        self.chkCloseServices.installEventFilter(self)
        self.tblServiceSettings()
        self.updateTypesClasses()

        self.edtCodeFilter.textChanged.connect(self.on_edtCodeFilter_textChanged)
        self.edtNameFilter.textChanged.connect(self.on_edtNameFilter_textChanged)
        self.edtIdFilter.textChanged.connect(self.on_edtIdFilter_textChanged)


    def on_table_doubleClicked(self, index):
        self._parent.setCurrentIndex(index.row())
        self._parent.hidePopup()


    def eventFilter(self, obj, event):
        if event.type() == QEvent.Show:
            self.cmbValue = self._parent.getValue()
        if event.type() == QEvent.Close:
            if self.cmbValue:
                self._parent.setFilter()
                self._parent.setValue(self.cmbValue)
        if obj == self.table:
            if event.type() == QEvent.KeyPress and event.key() in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Select):
                event.accept()
                index = self.tblService.currentIndex()
                self.on_table_doubleClicked(index)
                return True
        return QtGui.QFrame.eventFilter(self, obj, event)


    def tblServiceSettings(self):
        pass

    def setTableFocus(self):
        self.tblService.setFocus()

    def resetEdits(self):
        self.cmbGroup.setValue(0)
        self.cmbSection.setValue(0)
        self.cmbType.setValue(0)
        self.cmbClass.setValue(0)
        self.edtCode.setText('')
        self.edtName.setText('')
        self.edtNote.setText('')
        self.edtId.setText('')
        self.edtInfis.setText('')
        self.chkEIS.setCheckState(Qt.PartiallyChecked)
        self.chkNomenclature.setCheckState(Qt.PartiallyChecked)
        self.edtRBServiceBegDate.setDate(QDate())
        self.edtRBServiceEndDate.setDate(QDate())
        self.edtBegCreateDate.setDate(QDate())
        self.edtEndCreateDate.setDate(QDate())
        self.chkCloseServices.setCheckState(Qt.Unchecked)


    def hideColumn(self, index):
        self.tblService.hideColumn(index)

    # def show(self):
    #     scrollBar = self.tblService.horizontalScrollBar()
    #     scrollBar.setValue(0)
    #     QtGui.QFrame.show(self)


    # def rowCount(self, index):
    #     return self._model.rowCount(None)
    #
    #
    # def searchCodeEx(self, searchString):
    #     return self._model.searchCodeEx(searchString)
    #
    #
    #
    # def setCurrentIndex(self, rowIndex):
    #     index = self._model.index(rowIndex, 0)
    #     self.tblService.setCurrentIndex(index)
    #
    #
    # def currentIndex(self):
    #     return self.tblService.currentIndex()


    def setSelectionCurrentIndex(self, index, selectionFlags):
        self.view().selectionModel().setCurrentIndex(index, selectionFlags)


    def model(self):
        return self.tblService.model()


    def setViewFocus(self):
        self.tblService.setFocus()


    def setSelectionModel(self, selectionModel):
        self.tblService.setSelectionModel(selectionModel)


    def view(self):
        return self.tblService


    # def loadData(self, addNone=True, filter='', order=None):
    #     self._addNone   = addNone
    #     self._filier    = filter
    #     self._order     = order
    #     self._model.loadData(addNone, filter, order)
    #
    #
    # def setFilter(self, filter='', order=None):
    #     self._filier    = filter
    #     self._order     = order
    #     self.loadData(self._addNone, filter, order)


    def reloadData(self):
        self._parent.reloadData()


    # def setModel(self, model):
    #     self._model = model
    #     self.tblService.setModel(model)


    def getFilterProperties(self):
        table = self.table
        cond = []
        properties = {}
        properties['group'] = forceRef(self.cmbGroup.value())
        properties['section'] = forceRef(self.cmbSection.value())
        properties['type'] = forceRef(self.cmbType.value())
        properties['class'] = forceRef(self.cmbClass.value())
        properties['code'] = forceStringEx(self.edtCode.text())
        properties['name'] = forceStringEx(self.edtName.text())
        properties['note'] = forceStringEx(self.edtNote.text())
        properties['serviceId'] = forceStringEx(self.edtId.text())
        properties['infis'] = forceStringEx(self.edtInfis.text())
        properties['EIS'] = self.chkEIS.checkState()
        properties['nomenclature'] = self.chkNomenclature.checkState()
        properties['begDate'] = forceDate(self.edtRBServiceBegDate.date())
        properties['endDate'] = forceDate(self.edtRBServiceEndDate.date())
        properties['createBegDate'] = forceDate(self.edtBegCreateDate.date())
        properties['createEndDate'] = forceDate(self.edtEndCreateDate.date())
        properties['closeServices'] = self.chkCloseServices.checkState()

        group = properties.get('group', None)
        if group:
            cond.append(table['group_id'].eq(group))

        section = properties.get('section', 0)
        type = properties.get('type', 0)
        class_ = properties.get('class', 0)
        if section:
            sectionRecord = QtGui.qApp.db.getRecord('rbServiceSection', ['code'], section)
            sectionCode = forceString(sectionRecord.value('code'))
            cond.append("""left(rbService.code, %d) = '%s'""" % (len(sectionCode), sectionCode))

            # cond.append("""(select code
            #                         from rbServiceSection
            #                         where id = %s)
            #                         = left(rbService.code, 1)""" % section)

            if type:
                cond.append("""(select code
                                from rbServiceType
                                where id = %s)
                                = substr(rbService.code from %d for 2)""" % (type, len(sectionCode)+1))

            if class_:
                cond.append("""rbService.code like concat('___.',
                        (select code
                                        from rbServiceClass
                                        where id = %s), '%%')
                                        """ % class_)

        code = properties.get('code', '')
        if code:
            cond.append(table['code'].likeBinary(addDots(code)))

        name = properties.get('name', '')
        if name:
            cond.append(table['name'].contain(name))

        note = properties.get('note', '')
        if note:
            cond.append(table['note'].contain(note))

        serviceId = properties.get('serviceId', '')
        if serviceId:
            cond.append(table['id'].eq(serviceId))

        infis = properties.get('infis', '')
        if infis:
            cond.append(table['infis'].eq(infis))

        flagEIS = properties.get('EIS', Qt.PartiallyChecked)
        if flagEIS != Qt.PartiallyChecked:
            cond.append(table['eisLegacy'].eq(flagEIS != Qt.Unchecked))

        flagNomenclature = properties.get('nomenclature', Qt.PartiallyChecked)
        if flagNomenclature != Qt.PartiallyChecked:
            cond.append(table['nomenclatureLegacy'].eq(flagNomenclature != Qt.Unchecked))

        begDate = properties.get('begDate', QDate())
        if begDate:
            cond.append(table['begDate'].ge(forceString(begDate.toString(Qt.ISODate))))

        endDate = properties.get('endDate', QDate())
        if endDate:
            cond.append(table['endDate'].le(forceString(endDate.toString(Qt.ISODate))))

        begCreateDate = properties.get('createBegDate', QDate())
        if begCreateDate:
            cond.append(table['createDatetime'].ge(begCreateDate))

        endCreateDate = properties.get('createEndDate', QDate())
        if endCreateDate:
            cond.append(table['createDatetime'].lt(endCreateDate.addDays(1)))

        if self.chkIsFilterServiceByCurrentCode.isChecked() and self.filterByCode:
            cond.append(self.filterByCode)

        flagCloseServices = properties.get('closeServices', Qt.Unchecked)
        if flagCloseServices:
            cond.append(table['endDate'].ge(forceString(QDate.currentDate().toString(Qt.ISODate))))

        return cond


    def on_buttonBox_apply(self):
        db = QtGui.qApp.db
        f = db.joinAnd(self.getFilterProperties())
        self.clearFilterFields()
        self._parent.setFilter(f)
        if self.model().rowCount():
            self.tabWidget.setCurrentIndex(0)


    def on_buttonBox_reset(self):
        self.resetEdits()
        self._parent.setFilter('')


    # def selectItemByIndex(self, index):
    #     row = index.row()
    #     self.emit(SIGNAL('serviceSelected(int)'), row)
    #     self.hide()


    def callWithIdSave(self, func):
        rowIndex = self.view().currentIndex().row()
        id = self.model().model().getId(rowIndex)
        func()
        self.id = id
        rowIndex = self.model().model().searchId(id)
        # if rowIndex > -1 and rowIndex < self._model.rowCount():
        #     self.emit(SIGNAL('serviceSelected(int)'), rowIndex)


    @pyqtSignature('QAbstractButton*')
    def on_buttonBox_clicked(self, button):
        rowIndex = self.view().currentIndex().row()
        id = self.model().model().getId(rowIndex)
        if not self.id:
            self.id = id
        buttonCode = self.buttonBox.standardButton(button)
        if buttonCode == QtGui.QDialogButtonBox.Ok:
            self.on_buttonBox_apply()
            rowIndex = self.model().model().searchId(id)
            self.id = id
        elif buttonCode == QtGui.QDialogButtonBox.Cancel:
            self.on_buttonBox_reset()
            rowIndex = self.model().model().searchId(id)
        # if rowIndex > -1 and rowIndex < self._model.rowCount():
        #     self.emit(SIGNAL('serviceSelected(int)'), rowIndex)


    @pyqtSignature('QModelIndex')
    def on_tblService_clicked(self, index):
        self._parent.setCurrentIndex(index.row())


    def updateTypesClasses(self):
        code = self.cmbSection.code()
        if code and code != "0":
            self.edtCode.setText(code)
            self.cmbType.setEnabled(True)
            self.cmbType.setFilter('section="%s"'%code)
            if code in (u'А', u'В'):
                self.cmbClass.setEnabled(True)
                self.cmbClass.setFilter('section="%s"'%code)
            else:
                self.cmbClass.setEnabled(False)
        else:
            self.cmbType.setValue(0)
            self.cmbType.setEnabled(False)
            self.cmbClass.setValue(0)
            self.cmbClass.setEnabled(False)


    @pyqtSignature('int')
    def on_cmbSection_currentIndexChanged(self, val):
        self.updateTypesClasses()

    # def eventFilter(self, obj, event):
    #     if event.type() == QEvent.KeyPress:
    #         key = event.key()
    #         if key in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_E, Qt.Key_G):
    #             if key == Qt.Key_E:
    #                 obj.keyPressEvent(event)
    #             if key in (Qt.Key_Return, Qt.Key_Enter):
    #                 return False
    #             self.keyPressEvent(event)
    #             return False
    #         if  key == Qt.Key_Tab:
    #             self.focusNextPrevChild(True)
    #             return True
    #     return False
    #
    #
    # def keyPressEvent(self, event):
    #     if event.key() in (Qt.Key_Return, Qt.Key_Enter):
    #         if self.tabWidget.currentIndex():
    #             self.callWithIdSave(self.on_buttonBox_applied)
    #         else:
    #             index = self.tblService.selectedIndexes()
    #             if index:
    #                 self.selectItemByIndex(index[0])
    #     if (event.modifiers() == Qt.ControlModifier and event.key() == Qt.Key_E):
    #         self.tabWidget.setCurrentIndex(0)
    #     if (event.modifiers() == Qt.ControlModifier and event.key() == Qt.Key_G):
    #         self.tabWidget.setCurrentIndex(1)
    #     QtGui.QFrame.keyPressEvent(self, event)


    def setServiceFilterByCode(self, code, visitServiceFilter):
        self.chkIsFilterServiceByCurrentCode.setChecked(True)
        fCode = parseServiceFilter(visitServiceFilter, code)
        if bool(fCode):
            self.filterByCode = 'rbService.`code` LIKE \'%%%s%%\'' % fCode
            self._parent.setFilter(self.filterByCode)
            rowIndex = self._model.searchCode(code)
            self._parent.setCurrentIndex(rowIndex)
            command = QtGui.QItemSelectionModel.Select | QtGui.QItemSelectionModel.Current | QtGui.QItemSelectionModel.Rows
            self.setSelectionCurrentIndex(rowIndex, command)
            self.setCurrentIndex(rowIndex)


    def clearFilterFields(self):
        self.edtCodeFilter.setText('')
        self.edtNameFilter.setText('')
        self.edtIdFilter.setText('')


    def on_edtCodeFilter_textChanged(self, code):
        db = QtGui.qApp.db
        table = self.table
        cond = db.joinAnd(self.getFilterProperties())
        _filter = []
        if code:
            _filter.append(table['code'].like('%' + unicode(code) + '%'))
        if self.edtNameFilter.text():
            _filter.append(table['name'].like('%' + unicode(self.edtNameFilter.text()) + '%'))
        if self.edtIdFilter.text():
            _filter.append("rbService.`id` LIKE '{0}%'".format(unicode(self.edtIdFilter.text())))
        if cond and _filter:
            _filter = db.joinAnd([cond, db.joinAnd(_filter)])
        else:
            _filter = db.joinAnd(_filter)
        self._parent.setFilter(_filter)


    def on_edtNameFilter_textChanged(self, name):
        db = QtGui.qApp.db
        table = self.table
        cond = db.joinAnd(self.getFilterProperties())
        _filter = []
        if name:
            _filter.append(table['name'].like('%' + unicode(name) + '%'))
        if self.edtCodeFilter.text():
            _filter.append(table['code'].like('%' + unicode(self.edtCodeFilter.text()) + '%'))
        if self.edtIdFilter.text():
            _filter.append("rbService.`id` LIKE '{0}%'".format(unicode(self.edtIdFilter.text())))
        if cond and _filter:
            _filter = db.joinAnd([cond, db.joinAnd(_filter)])
        else:
            _filter = db.joinAnd(_filter)
        self._parent.setFilter(_filter)


    def on_edtIdFilter_textChanged(self, idValue):
        db = QtGui.qApp.db
        currentId = None
        # if self._parent.currentIndex() != -1:
        #     currentId = self.model().sourceModel().getId(self._parent.currentIndex())

        table = self.table
        cond = db.joinAnd(self.getFilterProperties())
        _filter = []
        if idValue:
            # _filter.append(table['id'].like(unicode(idValue) + '%'))
            _filter.append("rbService.`id` LIKE '{0}%'".format(unicode(idValue)))
        if self.edtNameFilter.text():
            _filter.append(table['name'].like('%' + unicode(self.edtNameFilter.text()) + '%'))
        if self.edtCodeFilter.text():
            _filter.append(table['code'].like('%' + unicode(self.edtCodeFilter.text()) + '%'))
        if cond and _filter:
            _filter = db.joinAnd([cond, db.joinAnd(_filter)])
        else:
            _filter = db.joinAnd(_filter)
        self._parent.setFilter(_filter)
        # if currentId:
        #     indexId = self.model().sourceModel().getIndexById(currentId)
        #     self.model().selectionModel.setCurrentIndex(self._model.index(indexId, 0), QtGui.QItemSelectionModel.ClearAndSelect)
        #     self.view().scrollTo(self.view().model().index(indexId, 1))


class CRBServiceComboBox(CRBComboBox):
    def __init__(self, parent, filterByHospitalBedsProfile=False, additionalIdList=[]):
        QtGui.QComboBox.__init__(self, parent)
        self._searchString = ''
        self.showFields = CRBComboBox.showCodeAndName
        self._tableName = 'rbService'
        self._addNone = True
        self._needCache = True
        self._filier = ''
        self._order = ''
        self._specialValues = None
        self.setSizeAdjustPolicy(QtGui.QComboBox.AdjustToMinimumContentsLength)
        self.preferredWidth = None
        self.popupView = CRBPopupView(self)
        self.setView(self.popupView)
        self.popupView = CRBServiceComboBoxPopup(self, self.popupView)
        self.setModelColumn(self.showFields)
        self.setModel(CRBServiceComboBoxModel(self))
        # self.popupView.setFrameShape(QtGui.QFrame.NoFrame)
        self.readOnly = False
        self.isWheel = True
        self.installEventFilter(self)
        self._staticFilter = None
        self._filterByHospitalBedsProfileIdList = None

        self._filterByHospitalBedsProfile = filterByHospitalBedsProfile
        self._additionalIdList = additionalIdList
        if filterByHospitalBedsProfile:
            self.createFilterByHospitalBedsProfile()

        self.reloadData()


    def setStaticFilter(self, filter):
        if filter != self._staticFilter:
            db = QtGui.qApp.db

            if self._staticFilter and self._staticFilter in self._filier:
                self._filier = self._filier.replace(self._staticFilter, filter)
            else:
                self._filier = db.joinAnd([self._filier, filter]) if self._filier else filter
                # self._filier = self._filier.replace(self._staticFilter, filter)
            self._staticFilter = filter
            # self._model.setStaticFilter(filter)
            self.reloadData()


    def createFilterByHospitalBedsProfile(self):
        if self._filterByHospitalBedsProfileIdList is None:
            db = QtGui.qApp.db

            tableOrgStructure    = db.table('OrgStructure')
            tableOrgStructureHB  = db.table('OrgStructure_HospitalBed')
            tableOrgStructureHBP = db.table('rbHospitalBedProfile')

            queryTable = tableOrgStructure.innerJoin(tableOrgStructureHB,
                                                     tableOrgStructure['id'].eq(tableOrgStructureHB['master_id']))
            queryTable = queryTable.innerJoin(tableOrgStructureHBP,
                                              tableOrgStructureHB['profile_id'].eq(tableOrgStructureHBP['id']))

            cond = [tableOrgStructure['type'].eq(0),
                    tableOrgStructure['deleted'].eq(0)]

            field = tableOrgStructureHBP['service_id'].name()

            self._filterByHospitalBedsProfileIdList = db.getDistinctIdList(queryTable, field, cond)


    # def loadData(self, addNone=True, filter='', order=None):
    #     self.popupView.loadData(addNone, filter, order)


    def setFilter(self, filter='', order=None, addNone=None):
        db = QtGui.qApp.db
        if self._staticFilter:
            filter = db.joinAnd([self._staticFilter, filter]) if filter else self._staticFilter

        if self._filterByHospitalBedsProfile:
            table = db.table('rbService')
            filterIdList = []
            filterIdList.extend(self._filterByHospitalBedsProfileIdList)
            filterIdList.extend(self._additionalIdList)
            filterIdListCond = table['id'].inlist(filterIdList)
            filter = db.joinAnd([filterIdListCond, filter]) if filter else filterIdListCond

        self._filier    = filter
        self._order     = order
        self._addNone   = addNone if addNone else self._addNone
        self.setTable(self._tableName, self._addNone, filter, order, self._specialValues, self._needCache)


    def setTable(self, tableName='rbService', addNone=True, filter='', order=None, specialValues=None, needCache=True, force=False):
        self._tableName = tableName
        self._addNone   = addNone
        self._filier    = filter
        self._order     = order
        self._needCache = needCache
        self._specialValues = specialValues
        self._model.setTable(tableName, addNone, filter, order, specialValues, needCache, force=force)


    def showPopup(self):
        # if not self.dataLoaded():
        #     self.reloadData()
        # self._searchString = ''
        # pos = self.rect().bottomLeft()
        # pos2 = self.rect().topLeft()
        # pos = self.mapToGlobal(pos)
        # pos2 = self.mapToGlobal(pos2)
        # size = self.popupView.sizeHint()
        # width = max(size.width(), self.width())
        # size.setWidth(width)
        # screen = QtGui.QApplication.desktop().availableGeometry(pos)
        # pos.setX( max(min(pos.x(), screen.right()-size.width()), screen.left()) )
        # pos.setY( max(min(pos.y(), screen.bottom()-size.height()), screen.top()) )
        # self.popupView.move(pos)
        # self.popupView.resize(size)
        # self.popupView.setTableFocus()
        # self.popupView.show()
        if not self.isReadOnly():
            self._searchString = ''
            view = self.popupView.view()
            frame = self.popupView
            # для комбобоксов с предустановленными фильтрами
            frame.filter = '' if not self._filier else self._filier
            # sizeHint = view.sizeHint()
            pos = self.mapToGlobal(self.rect().bottomLeft())
            size = frame.sizeHint()
            screen = QtGui.QApplication.desktop().availableGeometry(pos)
            size.setWidth(screen.width())
            pos.setX(max(min(pos.x(), screen.right() - size.width()), screen.left()))
            pos.setY(max(min(pos.y(), screen.bottom() - size.height()), screen.top()))
            selectionModel = view.selectionModel()
            selectionModel.setCurrentIndex(self._model.index(self.currentIndex(), 1), QtGui.QItemSelectionModel.ClearAndSelect)
            view.scrollTo(view.model().index(self.currentIndex(), 1), QtGui.QAbstractItemView.PositionAtTop)
            # adjustPopupToWidget(self, frame, True, max(sizeHint.width(), self.preferredWidth), view.height())
            frame.tabWidget.setCurrentIndex(0)
            frame.move(pos)
            frame.resize(size)
            frame.show()
            view.setFocus()
            view.horizontalScrollBar().setValue(0)
            view.resizeColumnToContents(0)
            view.resizeColumnToContents(1)
            # view.setColumnWidth(0, 100)
            # view.setColumnWidth(1, 450)


    # def currentIndex(self):
    #     return self.popupView.currentIndex()


    # def lookup(self):
    #     i, self._searchString = self.popupView.searchCodeEx(self._searchString)
    #     if i>=0 and i!=self.currentIndex():
    #         self.setIndex(i)


    # def setValue(self, itemId):
    #     if not self.dataLoaded():
    #         self.reloadData()
    #     if itemId is None:
    #         self.resetValue()
    #     else:
    #         rowIndex = self._model.searchId(itemId)
    #         self.setIndex(rowIndex)


    def resetValue(self):
        self.setIndex(0)


    def setValueByRow(self, rowIndex):
        itemId = self._model.getId(rowIndex)
        self.setValue(itemId)


    # def value(self):
    #     rowIndex = self.currentIndex().row()
    #     value = self._model.getId(rowIndex)
    #     return value


    # def setCode(self, code):
    #     if not self.dataLoaded():
    #         self.reloadData()
    #     rowIndex = self._model.searchCode(code)
    #     self.setIndex(rowIndex)


    def setIndex(self, rowIndex):
        # if not self.dataLoaded():
        #     self.reloadData()
        # if rowIndex is None:
        #     return
        # self.popupView.setCurrentIndex(rowIndex)
        self.setCurrentIndex(rowIndex)


    # def code(self):
    #     rowIndex = self.currentIndex().row()
    #     if rowIndex > -1:
    #         return self.model().getCode(rowIndex)
    #     return None


    # def setShowFields(self, showFields):
    #     pass


    # def setPreferredWidth(self, preferredWidth):
    #     pass


    def setServiceFilterByCode(self, visitServiceFilter):
        b = bool(trim(visitServiceFilter))
        self.popupView.chkIsFilterServiceByCurrentCode.setEnabled(b)
        if b:
            code = self.code()
            if code not in ('0', None, '-', ''):
                self.popupView.setServiceFilterByCode(code, visitServiceFilter)


    def dataLoaded(self):
        d = self.model().d
        return d and d.isLoaded() or not self.model().resetRequired
        # return self.model().d.isLoaded()

    def hidePopup(self):
        self.popupView.hide()
#
#
# ##############################################################################
#
#


class CRBServiceComboBoxModel(CRBModel):
    filterByHospitalBedsProfileIdList = None
    def __init__(self, parent, filterByHospitalBedsProfile=False, additionalIdList=[]):
        QAbstractTableModel.__init__(self, parent)
        # self._filter       = u''
        # self._staticFilter = None
        # self._addNone      = True
        # self._order        = None
        # self._table        = QtGui.qApp.db.table('rbService')
        # self._items        = []
        # self._mapIdToRow   = {}
        # self._mapCodeToRow = {}
        # self._dataLoaded   = False
        # self._filterByHospitalBedsProfile = filterByHospitalBedsProfile
        # self._additionalIdList = additionalIdList
        # if filterByHospitalBedsProfile:
        #     self._createFilterByHospitalBedsProfile()

        # self._staticFilter = None

        self.d = None
        self.resetRequired = False
        self.readOnly = False


    def columnCount(self, index=None):
        return 4 # code, name, id


    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if orientation == Qt.Horizontal:
            if role == Qt.DisplayRole:
                if section == 0:
                    return toVariant(u'Код')
                elif section == 1:
                    return toVariant(u'Наименование')
                elif section == 3:
                    return toVariant(u'ID записи')
        return QVariant()


    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return QVariant()
        else:
            row = index.row()
            column = index.column()
            serviceId = self.d.getId(row)

            if role == Qt.ToolTipRole and serviceId:
                serviceRecord = self.d.buff[row]
                if serviceRecord:
                    serviceEndDate = self.d.getDate(row)
                    if serviceEndDate <= QDate.currentDate():
                        return u"Данная услуга не является актуальной"
                    else:
                        return u""
                else:
                    return u""

            if role == Qt.FontRole and serviceId:
                serviceRecord = self.d.buff[row]
                if serviceRecord:
                    serviceEndDate = self.d.getDate(row)
                    font = QFont()
                    if serviceEndDate <= QDate.currentDate():
                        font.setItalic(True)
                        font.setBold(True)
                        return font
                    else:
                        return font

            if role == Qt.DisplayRole or role == Qt.EditRole:
                if row < self.d.getCount():
                    return QVariant(self.d.getString(row, column))
            elif role == Qt.ToolTipRole:
                return QVariant(self.d.getString(row, column))
        return QVariant()


    def cols(self):
        # для CSortFilterProxyTableModel
        from library.TableModel import CCol
        return [
            CCol('', ['code'], 60, 'l'),
            CCol('', ['name'], 250, 'l'),
            CCol('', ['id'], 20, 'l'),
        ]


    def setTable(self, tableName, addNone=True, filter='', order=None, specialValues=None, needCache=True, force=False):
        d = self.d
        if d and d.isLoaded() or self.resetRequired:
            if hasattr(self, 'beginResetModel'):
                self.beginResetModel()
            self.d = CRBServiceModelDataCache.getData(tableName, addNone, filter, order, specialValues, needCache, force)
            if hasattr(self, 'endResetModel'):
                self.endResetModel()
            else:
                self.reset()
        else:
            self.d = CRBServiceModelDataCache.getData(tableName, addNone, filter, order, specialValues, needCache, force)


class CRBServiceInDocTableCol(CRBInDocTableCol):
    def createEditor(self, parent):
        editor = CRBServiceComboBox(parent)
        editor.setTable(self.tableName, addNone=self.addNone, filter=self.filter, force=self.force)
        editor.setShowFields(self.showFields)
        editor.setPreferredWidth(self.preferredWidth)
        self.force = False
        return editor


    def setEditorData(self, editor, value, record):
        editor.setValue(forceRef(value))


    def toString(self, val, record):
        cache = CRBServiceModelDataCache.getData(self.tableName, True)
        text = cache.getStringById(forceInt(val), self.showFields)
        return toVariant(text)


    def getSortString(self, val, record):
        cache = CRBServiceModelDataCache.getData(self.tableName, True)
        text = QString(forceString(cache.getStringById(forceInt(val), self.showFields)).lower())
        return toVariant(text)


    def toStatusTip(self, val, record):
        cache = CRBServiceModelDataCache.getData(self.tableName, True)
        text = cache.getStringById(forceInt(val), CRBComboBox.showName)
        return toVariant(text)


class CRBServiceModelData(CRBModelData):

    def getString(self, index, showFields):
        if self._notLoaded:
            self.load()

        if showFields == 0:
            return self.getCode(index)
        elif showFields == 1:
            return self.getName(index)
        elif showFields == 2:
            return '%-*s | %s' % (self.maxCodeLen, self.getCode(index), self.getName(index))
        elif showFields == 3:
            return self.getId(index)
        else:
            return 'bad field %s' % showFields

    def load(self):
        if self._specialValues:
            for fakeId, fakeCode, name in self._specialValues:
                self.addItem(fakeId, fakeCode, name, QDate(2200, 1, 1))
        if self._addNone:
            self.addItem(None, '0', u'не задано', QDate(2200, 1, 1))
        db = QtGui.qApp.db
        where = (' WHERE ' + self._filter) if self._filter else ''
        # добавил cast(code as signed) для корректной сортировки
        order = ' ORDER BY ' + (self._order if self._order else 'cast(code as signed), code, name')
        query = db.query('SELECT id, code, name, endDate FROM rbService' + where + order)
        value = query.value
        while query.next():
            id = value(0).toInt()[0]
            code = value(1).toString()
            name = value(2).toString()
            endDate = value(3).toDate()
            self.addItem(id, code, name, endDate)
        self._timestamp = QDateTime.currentDateTime()
        self._checkSum = getRBCheckSum(self._tableName)
        self._notLoaded = False

    def addItem(self, id, code, name, endDate):
        self.mapIdToIndex[id] = len(self.buff)
        self.buff.append((id, code, name, endDate))
        self.maxCodeLen = max(self.maxCodeLen, len(code))

    def getDate(self, index):
        if self._notLoaded or len(self.buff[index]) != 4:
            self.load()
        if index < 0:
            return None
        return self.buff[index][3]


class CRBServiceModelDataCache(CRBModelDataCache):

    @classmethod
    def getData(cls, tableName, addNone=True, filter='', order=None, specialValues=None, needCache=True, force=False):
        strTableName = unicode(tableName)
        if isinstance(specialValues, list):
            specialValues = tuple(specialValues)
        key = (strTableName, addNone, filter, order, specialValues)
        result = cls.mapTableToData.get(key, None)
        if not result or force or result.isObsolete():
            result = CRBServiceModelData(strTableName, addNone, filter, order, specialValues)
            cls.connect()
            if needCache:
                cls.mapTableToData[key] = result
        return result
