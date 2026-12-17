# -*- coding: utf-8 -*-
#############################################################################
##
## Copyright (C) 2006-2012 Chuk&Gek and Vista Software. All rights reserved.
## Copyright (C) 2012-2021 SAMSON Group. All rights reserved.
##
#############################################################################
##
## Это программа является свободным программным обеспечением.
## Вы можете использовать, распространять и/или модифицировать её согласно
## условиям GNU GPL версии 3 или любой более поздней версии.
##
#############################################################################

from PyQt4.QtCore import Qt, pyqtSignature
from PyQt4 import QtGui

from library.interchange import (setRBComboBoxValue,
                                 getRBComboBoxValue,
                                 getSpinBoxValue,
                                 setSpinBoxValue, getDoubleBoxValue, setDoubleBoxValue
                                 )
from library.ItemsListDialog import CItemEditorBaseDialog
from library.Utils import forceDate, forceStringEx, forceRef
from library.crbcombobox import CRBComboBox

from Accounting.Ui_MunicipalOrderPlanEditDialog import Ui_MunicipalOrderPlanEditDialog


class CMunicipalOrderPlanEditDialog(CItemEditorBaseDialog, Ui_MunicipalOrderPlanEditDialog):
    def __init__(self,  parent):
        CItemEditorBaseDialog.__init__(self, parent, 'MunicipalOrder')
        self.setupUi(self)
        self.setupDirtyCather()
        self.setWindowFlags(self.windowFlags() | Qt.WindowMaximizeButtonHint)
        self.setWindowTitleEx(u'Муниципальный заказ')
        self.edtYear.setValue(parent.edtYear.value())
        self.edtQuarter.setValue(parent.edtQuarter.value())
        self.updateQuarterMonths()

        max_float = float('inf')
        self.edtFirstSum.setMaximum(max_float)
        self.edtSecondSum.setMaximum(max_float)
        self.edtThirdSum.setMaximum(max_float)

        self.cmbMedicalAidType.setShowFields(CRBComboBox.showCodeAndName)
        self.cmbMedicalAidType.setTable('rbMedicalAidType')
        self.cmbHospitalBedProfile.setShowFields(CRBComboBox.showCodeAndName)
        self.cmbHospitalBedProfile.setTable('rbHospitalBedProfile')
        self.cmbSpeciality.setShowFields(CRBComboBox.showCodeAndName)
        self.cmbSpeciality.setTable('rbSpeciality')


    def setRecord(self, record):
        CItemEditorBaseDialog.setRecord(self, record)
        setSpinBoxValue(self.edtYear,                  record, 'year')
        setSpinBoxValue(self.edtQuarter,               record, 'quarter')
        setRBComboBoxValue(self.cmbOrganisationPayer,  record, 'payer_id')
        setRBComboBoxValue(self.cmbMedicalAidType,     record, 'medicalAidType_id')
        setRBComboBoxValue(self.cmbHospitalBedProfile, record, 'hospitalBedProfile_id')
        setRBComboBoxValue(self.cmbSpeciality,         record, 'speciality_id')
        setSpinBoxValue(self.edtFirstVisitAmount,      record, 'firstMonthVisitAmount')
        setDoubleBoxValue(self.edtFirstSum,            record, 'firstMonthSum')
        setSpinBoxValue(self.edtSecondVisitAmount,     record, 'secondMonthVisitAmount')
        setDoubleBoxValue(self.edtSecondSum,           record, 'secondMonthSum')
        setSpinBoxValue(self.edtThirdVisitAmount,      record, 'thirdMonthVisitAmount')
        setDoubleBoxValue(self.edtThirdSum,            record, 'thirdMonthSum')
        # self.applyFinanceFilter()
        self.setIsDirty(False)


    def getRecord(self):
        record = CItemEditorBaseDialog.getRecord(self)
        getSpinBoxValue(self.edtYear,                  record, 'year')
        getSpinBoxValue(self.edtQuarter,               record, 'quarter')
        getRBComboBoxValue(self.cmbOrganisationPayer,  record, 'payer_id')
        getRBComboBoxValue(self.cmbMedicalAidType,     record, 'medicalAidType_id')
        getRBComboBoxValue(self.cmbHospitalBedProfile, record, 'hospitalBedProfile_id')
        getRBComboBoxValue(self.cmbSpeciality,         record, 'speciality_id')
        getSpinBoxValue(self.edtFirstVisitAmount,      record, 'firstMonthVisitAmount')
        getDoubleBoxValue(self.edtFirstSum,            record, 'firstMonthSum')
        getSpinBoxValue(self.edtSecondVisitAmount,     record, 'secondMonthVisitAmount')
        getDoubleBoxValue(self.edtSecondSum,           record, 'secondMonthSum')
        getSpinBoxValue(self.edtThirdVisitAmount,      record, 'thirdMonthVisitAmount')
        getDoubleBoxValue(self.edtThirdSum,            record, 'thirdMonthSum')
        return record


    def updateQuarterMonths(self):
        if self.edtQuarter.value() == 1:
            self.gbFirstMonth.setTitle(u'Январь')
            self.gbSecondMonth.setTitle(u'Февраль')
            self.gbThirdMonth.setTitle(u'Март')
        elif self.edtQuarter.value() == 2:
            self.gbFirstMonth.setTitle(u'Апрель')
            self.gbSecondMonth.setTitle(u'Май')
            self.gbThirdMonth.setTitle(u'Июнь')
        elif self.edtQuarter.value() == 3:
            self.gbFirstMonth.setTitle(u'Июль')
            self.gbSecondMonth.setTitle(u'Август')
            self.gbThirdMonth.setTitle(u'Сентябрь')
        else:
            self.gbFirstMonth.setTitle(u'Октябрь')
            self.gbSecondMonth.setTitle(u'Ноябрь')
            self.gbThirdMonth.setTitle(u'Декабрь')


    def checkDataEntered(self):
        result = True
        result = result and (self.cmbOrganisationPayer.value() or self.checkInputMessage(u'плательщик', True, self.cmbOrganisationPayer))
        result = result and (self.cmbMedicalAidType.value() or self.checkInputMessage(u'вид помощи', True, self.cmbMedicalAidType))
        if self.cmbSpeciality.isEnabled():
            result = result and (self.cmbSpeciality.value() or self.checkInputMessage(u'специальность', True, self.cmbSpeciality))
        else:
            result = result and (self.cmbHospitalBedProfile.value() or self.checkInputMessage(u'профиль койки', True, self.cmbHospitalBedProfile))
        return result


    @pyqtSignature('int')
    def on_edtQuarter_valueChanged(self):
        self.updateQuarterMonths()


    @pyqtSignature('int')
    def on_cmbMedicalAidType_currentIndexChanged(self):
        mtCode = forceStringEx(QtGui.qApp.db.translate('rbMedicalAidType', 'id', forceRef(self.cmbMedicalAidType.value()), 'regionalCode'))
        if mtCode in ['11', '12', '301', '302', '41', '42', '51', '52', '511', '522', '43', '401', '402']:
            self.cmbHospitalBedProfile.setEnabled(True)
            self.lblHospitalBedProfile.setEnabled(True)
            self.cmbSpeciality.setEnabled(False)
            self.lblSpeciality.setEnabled(False)

            self.lblVisitAmount1.setText(u'Кол-во койко-дней:')
            self.lblVisitAmount2.setText(u'Кол-во койко-дней:')
            self.lblVisitAmount3.setText(u'Кол-во койко-дней:')
        else:
            self.cmbHospitalBedProfile.setEnabled(False)
            self.lblHospitalBedProfile.setEnabled(False)
            self.cmbSpeciality.setEnabled(True)
            self.lblSpeciality.setEnabled(True)

            self.lblVisitAmount1.setText(u'Кол-во посещений:')
            self.lblVisitAmount2.setText(u'Кол-во посещений:')
            self.lblVisitAmount3.setText(u'Кол-во посещений:')
