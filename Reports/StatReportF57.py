# -*- coding: utf-8 -*-
#############################################################################
##
## Copyright (C) 2006-2012 Chuk&Gek and Vista Software. All rights reserved.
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
from PyQt4.QtCore import QDate

from library.database   import addDateInRange
from library.MapCode    import createMapCodeToRowIdx
from library.Utils      import forceBool, forceInt, forceString

from Orgs.Utils         import getOrgStructureDescendants

from Reports.Report     import CReport, normalizeMKB
from Reports.ReportAcuteInfections import CReportAcuteInfectionsSetupDialog
from Reports.ReportBase import CReportBase, createTable
from Reports.ReportView import CPageFormat
from Reports.StatReport import CStatReport


MainRows = [
    (u'Всего,\nв том числе:', u'S00 - T98'),
    (u'поверхностные травмы', u'S00, S10, S20, S30, S40, S50, S60, S70, S80, S90, T00, T09.0, T11.0, T13.0, T14.0'),
    (u'открытые  раны, травмы кровеносных сосудов', u'S01, S09.0, S11, S15, S21, S25, S31, S35, S41, S45, S51, S55, S61, S65, S71, S75, S81, S85, S91, S95, T01, T06.3, T09.1, T11.1, T11.4, T13.1, T13.4, T14.1, T14.5'),
    (u'переломы черепа и лицевых костей', u'S02'),
    (u'травмы глаза  и глазницы', u'S05'),
    (u'внутричерепные травмы', u'S06'),
    (u'переломы костей верхней конечности', u'S42, S52, S62, T02.2, T02.4, T10'),
    (u'в том числе перелом нижнего конца лучевой кости, сочетанный перелом нижних концов локтевой и лучевой кости', u'S52.5, 6'),
    (u'переломы костей нижней конечности', u'S72, S82, S92, T02.3, T02.5, T12'),
    (u'в том числе перелом нижнего конца бедренной кости', u'S72.4'),
    (u'переломы позвоночника, костей туловища, других и неуточненных областей тела', u'S12, S22, S32, T02.0, T02.1, T02.7-9, T08, T14.2'),
    (u'вывихи, растяжения и перенапряжения капсульно-связочного аппарата суставов, травмы мышц и сухожилий', u'S03, S09.1, S13, S16, S23, S29.0, S33, S39.0, S43, S46, S53, S56, S63, S66, S73, S76, S83, S86, S93, S96, T03, T06.4, T09.2, T09.5, T11.2, T11.5, T13.2, T13.5, T14.3, T14.6'),
    (u'травмы нервов и спинного мозга', u'S04, S14, S24, S34, S44, S54, S64, S74, S84, S94, T06.0-T06.2, T09.3, T09.4, T11.3, T13.3, T14.4'),
    (u'размозжения (раздавливание), травматические ампутации', u'S07, S08, S17, S18, S28, S38, S47, S48, S57, S58, S67, S68, S77, S78, S87, S88, S97, S98, T04, T05, T09.6, T11.6, T13.6, T14.7'),
    (u'травмы внутренних органов грудной и брюшной областей, таза', u'S26, S27, S36, S37, S39.6-9, T06.5'),
    (u'термические и химические ожоги', u'T20 - T32'),
    (u'отравления лекарственными средствами, медикаментами и биологическими веществами, токсическое действие веществ, преимущественно немедицинского назначения', u'T36 - T65'),
    (u'осложнения хирургических и терапевтических вмешательств, не классифицированные в других рубриках', u'T80 - T88'),
    (u'последствия травм, отравлений, других воздействий внешних причин', u'T90 - T98'),
    (u'прочие', u'S09.2, 7-9, S19, S29.7 - 9, S49, S59, S69, S79, S89, S99, T02.6, T06.8, T07, T09.8 - 9, T11.8 - 9, T13.8 - 9, T14.8 - 9, T15 - T19, T33 - T35, T66 - T79'),
]

Rows1000 = [
    (u'Всего, из них:', u'S00-T98', u'1'),
    (u'трaвмы головы, всего', u'S00-S09', u'2'),
    (u'из них: перелом черепа и лицевых костей', u'S02', u'3'),
    (u'травма глаза и глазницы', u'S05', u'4'),
    (u'внутричерепная травма', u'S06', u'5'),
    (u'трaвмы шеи, всего', u'S10-S19', u'6'),
    (u'из них: перелом шейного отдела позвоночника', u'S12', u'7'),
    (u'травма нервов и спинного мозга на уровне шеи', u'S14', u'8'),
    (u'трaвмы грудной клетки, всего', u'S20-S29', u'9'),
    (u'из них: перелом ребра (ребер), грудины и грудного отдела позвоночника', u'S22', u'10'),
    (u'травма сердца', u'S26', u'11'),
    (u'травма других и неуточненных органов грудной полости', u'S27', u'12'),
    (u'трaвмы живота, нижней части спины, поясничного отдела позвоночника и таза, всего', u'S30-S39', u'13'),
    (u'из них: перелом пояснично-крестцового отдела позвоночника и костей таза', u'S32', u'14'),
    (u'травма органов брюшной полости', u'S36', u'15'),
    (u'травма тазовых органов', u'S37', u'16'),
    (u'травмы конечностей, в том числе:', u'S40-S99', u'17'),
    (u'трaвмы плечевого пояса и плеча, всего', u'S40-S49', u'18'),
    (u'из них: перелом на уровне плечевого пояса и плеча', u'S42', u'19'),
    (u'травматическая ампутация плечевого пояса и плеча', u'S48', u'20'),
    (u'трaвмы локтя и предплечья, всего', u'S50-S59', u'21'),
    (u'из них: перелом костей предплечья', u'S52', u'22'),
    (u'травматическая ампутация предплечья', u'S58', u'23'),
    (u'трaвмы запястья и кисти, всего', u'S60-S69', u'24'),
    (u'из них: перелом на уровне запястья и кисти', u'S62', u'25'),
    (u'травматическая ампутация запястья и кисти', u'S68', u'26'),
    (u'трaвмы области тазобедренного сустава и бедра, всего', u'S70-S79', u'27'),
    (u'из них: перелом бедренной кости', u'S72', u'28'),
    (u'травматическая ампутация области тазобедренного сустава и бедра', u'S78', u'29'),
    (u'трaвмы колена и голени, всего', u'S80-S89', u'30'),
    (u'из них: перелом костей голени, включая голеностопный сустав', u'S82', u'31'),
    (u'травматическая ампутация голени', u'S88', u'32'),
    (u'трaвмы области голеностопного сустава и стопы, всего', u'S90-S99', u'33'),
    (u'из них: перелом стопы, исключая перелом голеностопного сустава', u'S92', u'34'),
    (u'травматическая ампутация на уровне голеностопного сустава и стопы', u'S98', u'35'),
    (u'трaвмы неуточненной части туловища, конечности или области тела', u'T08-T14', u'36'),
    (u'последствия проникновения инородного тела через естественные отверстия', u'T15-T19', u'37'),
    (u'термические и химические ожоги, в том числе:', u'T20-T30', u'38'),
    (u'термические ожоги', u'**', u'39'),
    (u'химические ожоги', u'***', u'40'),
    (u'отморожение', u'T33-T35', u'41'),
    (u'отравление лекарственными средствами, медикаментами и биологическими веществами, всего', u'T36-T50', u'42'),
    (u'из них: отравление неопиоидными анальгезирующими, жаропонижающими и противоревматическими средствами', u'T39', u'43'),
    (u'отравление наркотиками', u'T40.0-T40.6', u'44'),
    (u'из них: опием', u'T40.0', u'45'),
    (u'героином', u'T40.1', u'46'),
    (u'другими опиоидами', u'T40.2', u'47'),
    (u'метадоном', u'T40.3', u'48'),
    (u'другими синтетическими наркотиками', u'T40.4', u'49'),
    (u'кокаином', u'T40.5', u'50'),
    (u'другими и неуточненными наркотиками', u'T40.6', u'51'),
    (u'отравление психодислептиками', u'T40.7-T40.9', u'52'),
    (u'каннабисом (производными)', u'T40.7', u'53'),
    (u'лизергидом (ЛСД)', u'T40.8', u'54'),
    (u'отравление противосудорожными, седативными, снотворными и противопаркинсоническими средствами', u'T42', u'55'),
    (u'из них: барбитуратами', u'T42.3', u'56'),
    (u'бензодиазепинами', u'T42.4', u'57'),
    (u'отравление психотропными средствами', u'T43', u'58'),
    (u'из них: антидепрессантами', u'T43.0-T43.2', u'59'),
    (u'антипсихотическими и нейролептическими препаратами', u'T43.3-T43.5', u'60'),
    (u'психостимулирующими средствами', u'T43.6', u'61'),
    (u'токсическое действие веществ, преимущественно немедицинского назначения', u'T51-T65', u'62'),
    (u'из них: токсическое действие алкоголя', u'T51', u'63'),
    (u'из него: этанола', u'T51.0', u'64'),
    (u'метанола', u'T51.1', u'65'),
    (u'токсическое действие органических растворителей', u'T52', u'66'),
    (u'токсическое действие разъедающих веществ', u'T54', u'67'),
    (u'из них: едких кислот', u'T54.2', u'68'),
    (u'едких щелочей', u'T54.3', u'69'),
    (u'токсическое действие металлов', u'T56', u'70'),
    (u'токсическое действие других неорганических веществ', u'T57', u'71'),
    (u'токсическое действие окиси углерода', u'T58', u'72'),
    (u'токсическое действие других газов, дымов и паров', u'T59', u'73'),
    (u'токсическое действие пестицидов', u'T60', u'74'),
    (u'токсическое действие других ядовитых веществ, содержащихся в съеденных пищевых продуктах', u'T62', u'75'),
    (u'токсическое действие других и неуточненных веществ', u'T65', u'76'),
    (u'из них: других уточненных веществ', u'T65.8', u'77'),
    (u'неуточненного вещества', u'T65.9', u'78'),
    (u'другие и неуточненные эффекты воздействия внешних причин', u'T66-T78', u'79'),
    (u'из них: эффекты воздействия высокой температуры', u'T67', u'80'),
    (u'эффекты воздействия низкой температуры', u'T68-T69', u'81'),
    (u'удушение', u'T71', u'82'),
    (u'поражение молнией', u'T75.0', u'83'),
    (u'утопление', u'T75.1', u'84'),
    (u'воздействие электрического тока', u'T75.4', u'85'),
    (u'некоторые ранние осложнения травмы', u'T79', u'86'),
    (u'осложнения хирургических и терaпевтических вмешaтельств', u'T80-T88', u'87'),
    (u'Из них: осложнения, связанные с внутренними ортопедическими протезными устройствами, имплантамии трансплантатами', u'T84', u'88'),
    (u'последствия трaвм, отрaвлений и других последствий внешних причин', u'T90-T98', u'89'),
]

Columns1000 = [
    ('V01-Y98', '4'),
    ('V01-V99', '5'),
    ('*', '6'),
    ('W00-X59', '7'),
    ('W00-W19', '8'),
    ('W65-W74', '9'),
    ('X00-X09', '10'),
    ('X40-X49', '11'),
    ('X42', '12'),
    ('X45', '13'),
    # (продолжение)
    ('X60-X84', '14'),
    ('X62', '15'),
    ('X65', '16'),
    ('X85-Y09', '17'),
    ('Y10-Y34', '18'),
    ('Y35-Y38', '19'),
    ('Y36', '20'),
    ('Y40-Y84', '21'),
    ('Y85-Y89', '22'),
]

Rows2000 = Rows1000
Columns2000 = Columns1000
Rows3000 = Rows1000
Columns3000 = Columns1000

LongDiagRanges = {
    u'*': u'[V01-V04].1, V06.1, V09.2-3, [V10-V29].4-9, '
        u'[V30-V38].5-9, V39.4-9, '
        u'[V40-V48].5-9, V49.4-9, '
        u'[V50-V58].5-9, V59.4-9, '
        u'[V60-V68].5-9, V69.4-9, '
        u'[V70-V78].5-9, V79.4-9, '
        u'V82.1, V82.9, [V83-V86].0-3, V87.0-9, V89.2-3',
    u'**': u'[T20-T21].0-3, T26.0-4, T27.0-3, T28.0-4, T29.0-3, T30.0-3',
    u'***': u'[T20-T21].4-7, T26.5-9, T27.4-7, T28.5-9, T29.4-7, T30.4-7',
}

def substituteDiagRanges(diagRanges):
    return [LongDiagRanges[diagRange] if diagRange in LongDiagRanges else diagRange for diagRange in diagRanges]

def isMKBExcluded(MKB):
    # T00-T07 и T31-T32 не считаются в форму
    return ('T00' <= MKB < 'T07.9') or ('T31' <= MKB < 'T32.9')


def selectData(params, isSeniors=False):
    stmt="""
SELECT
   COUNT(*) AS sickCount,
   Diagnosis.MKB AS MKB,
   Client.sex AS sex,
   rbTraumaType.code AS traumaType,
   (ADDDATE(Client.birthDate, INTERVAL 18 YEAR) <= Diagnosis.endDate) AS adult
FROM Diagnosis
LEFT JOIN Client ON Client.id = Diagnosis.client_id
LEFT JOIN rbDiagnosisType    ON rbDiagnosisType.id = Diagnosis.diagnosisType_id
LEFT JOIN rbDiseaseCharacter ON rbDiseaseCharacter.id = Diagnosis.character_id
LEFT JOIN rbTraumaType       ON rbTraumaType.id = Diagnosis.traumaType_id
WHERE
%s
GROUP BY MKB, sex, traumaType, adult
    """

    registeredInPeriod = params.get('registeredInPeriod', False)
    begDate            = params.get('begDate', QDate())
    endDate            = params.get('endDate', QDate())
    eventPurposeId     = params.get('eventPurposeId', None)
    eventTypeId        = params.get('eventTypeId', None)
    orgStructureId     = params.get('orgStructureId', None)
    personId           = params.get('personId', None)
    ageFrom            = params.get('ageFrom', 0)
    ageTo              = params.get('ageTo', 150)
    socStatusClassId   = params.get('socStatusClassId', None)
    socStatusTypeId    = params.get('socStatusTypeId', None)
    onlyFirstTime      = params.get('onlyFirstTime', False)
    notNullTraumaType  = params.get('notNullTraumaType', False)
    accountAccomp      = params.get('accountAccomp', False)
    locality           = params.get('locality', 0)
    isPersonPost       = params.get('isPersonPost', 0)

    db = QtGui.qApp.db
    tableDiagnosis  = db.table('Diagnosis')
    tableDiseaseCharacter = db.table('rbDiseaseCharacter')
    tableClient = db.table('Client')
    tableDiagnostic = db.table('Diagnostic')
    tablePerson = db.table('Person')
    tableDiagnosisType = db.table('rbDiagnosisType')

    cond = []
    cond.append(tableDiagnosis['deleted'].eq(0))
    cond.append(tableDiagnosis['mod_id'].isNull())

#    cond.append(tableDiagnosis['traumaType_id'].isNotNull())
    cond.append(tableDiagnosis['MKB'].gt('S'))
    cond.append(tableDiagnosis['MKB'].lt('U'))

#    cond.append(db.joinOr([tableDiagnosis['setDate'].isNull(), tableDiagnosis['setDate'].le(endDate)]))
#    cond.append(db.joinOr([tableDiagnosis['endDate'].ge(begDate), tableDiseaseCharacter['code'].eq('3')]))

    if onlyFirstTime:
        cond.append(tableDiagnosis['setDate'].le(endDate))
        cond.append(tableDiagnosis['setDate'].ge(begDate))
    else:
        cond.append(db.joinOr([tableDiagnosis['setDate'].isNull(), tableDiagnosis['setDate'].lt(endDate.addDays(1))]))
        cond.append(db.joinOr([tableDiagnosis['endDate'].ge(begDate), tableDiseaseCharacter['code'].eq('3')]))

    if notNullTraumaType:
        cond.append(tableDiagnosis['traumaType_id'].isNotNull())

    diagnosticQuery = tableDiagnostic
    diagnosticCond = [ tableDiagnostic['diagnosis_id'].eq(tableDiagnosis['id']),
                       tableDiagnostic['deleted'].eq(0)
                     ]
    if registeredInPeriod:
        addDateInRange(diagnosticCond, tableDiagnostic['setDate'], begDate, endDate)
    if isPersonPost:
        tableRBPost = db.table('rbPost')
        diagnosticQuery = diagnosticQuery.innerJoin(tablePerson, tablePerson['id'].eq(tableDiagnostic['person_id']))
        diagnosticQuery = diagnosticQuery.innerJoin(tableRBPost, tableRBPost['id'].eq(tablePerson['post_id']))
        diagnosticCond.append(tablePerson['deleted'].eq(0))
        if isPersonPost == 1:
            diagnosticCond.append('''LEFT(rbPost.code, 1) IN ('1','2','3') ''')
        elif isPersonPost == 2:
            diagnosticCond.append('''LEFT(rbPost.code, 1) IN ('4','5','6','7','8','9')''')
    if personId:
        diagnosticCond.append(tableDiagnostic['person_id'].eq(personId))
    elif orgStructureId:
        if not isPersonPost:
            diagnosticQuery = diagnosticQuery.leftJoin(tablePerson, tablePerson['id'].eq(tableDiagnostic['person_id']))
            diagnosticCond.append(tablePerson['deleted'].eq(0))
        diagnosticCond.append(tablePerson['orgStructure_id'].inlist(getOrgStructureDescendants(orgStructureId)))
    else:
        if not isPersonPost:
            diagnosticQuery = diagnosticQuery.leftJoin(tablePerson, tablePerson['id'].eq(tableDiagnostic['person_id']))
            diagnosticCond.append(tablePerson['deleted'].eq(0))
        diagnosticCond.append(tablePerson['org_id'].eq(QtGui.qApp.currentOrgId()))
    if eventTypeId:
        tableEvent = db.table('Event')
        diagnosticQuery = diagnosticQuery.leftJoin(tableEvent, tableEvent['id'].eq(tableDiagnostic['event_id']))
        diagnosticCond.append(tableEvent['eventType_id'].eq(eventTypeId))
    elif eventPurposeId:
        tableEvent = db.table('Event')
        tableEventType = db.table('EventType')
        diagnosticQuery = diagnosticQuery.leftJoin(tableEvent, tableEvent['id'].eq(tableDiagnostic['event_id']))
        diagnosticQuery = diagnosticQuery.leftJoin(tableEventType, tableEventType['id'].eq(tableEvent['eventType_id']))
        diagnosticCond.append(tableEventType['purpose_id'].eq(eventPurposeId))
    cond.append(db.existsStmt(diagnosticQuery, diagnosticCond))

#    if sex:
#        cond.append(tableClient['sex'].eq(sex))
    if ageFrom <= ageTo:
        if isSeniors:
            cond.append('Diagnosis.endDate >= ADDDATE(Client.birthDate, INTERVAL IF(Client.sex = 2 AND %d < 55, 55, IF(Client.sex = 1 AND %d < 60, 60, %d)) YEAR)'%(ageFrom, ageFrom, ageFrom))
            cond.append(tableClient['sex'].ne(0))
            cond.append('Diagnosis.endDate < SUBDATE(ADDDATE(Client.birthDate, INTERVAL %d YEAR),1)'%(ageTo+1))
        else:
            cond.append('Diagnosis.endDate >= ADDDATE(Client.birthDate, INTERVAL %d YEAR)'%ageFrom)
            cond.append('Diagnosis.endDate < SUBDATE(ADDDATE(Client.birthDate, INTERVAL %d YEAR),1)'%(ageTo+1))
    if socStatusTypeId:
        subStmt = ('SELECT ClientSocStatus.id FROM ClientSocStatus WHERE '
                  +'ClientSocStatus.deleted=0 AND ClientSocStatus.client_id=Client.id AND '
                  +'ClientSocStatus.socStatusType_id=%d' % socStatusTypeId)
        cond.append('EXISTS('+subStmt+')')
    elif socStatusClassId:
        subStmt = ('SELECT ClientSocStatus.id FROM ClientSocStatus WHERE '
                  +'ClientSocStatus.deleted=0 AND ClientSocStatus.client_id=Client.id AND '
                  +'ClientSocStatus.socStatusClass_id=%d' % socStatusClassId)
        cond.append('EXISTS('+subStmt+')')
    if not accountAccomp:
        cond.append(tableDiagnosisType['code'].inlist(['1', '2', '4']))
    if locality:
        # 1: горожане, isClientVillager == 0 или NULL
        # 2: сельские жители, isClientVillager == 1
        cond.append('IFNULL(isClientVillager(Client.id), 0) = %d' % (locality-1))
    return db.query(stmt % db.joinAnd(cond))


def selectDataNew(params, isSeniors=False):
    stmt="""
SELECT
   COUNT(*) AS sickCount,
   Diagnosis.MKB AS MKB,
   Diagnosis.MKBEx AS MKBEx,
   rbTraumaType.code AS traumaType
FROM Diagnosis
LEFT JOIN Client ON Client.id = Diagnosis.client_id
LEFT JOIN rbDiagnosisType    ON rbDiagnosisType.id = Diagnosis.diagnosisType_id
LEFT JOIN rbDiseaseCharacter ON rbDiseaseCharacter.id = Diagnosis.character_id
LEFT JOIN rbTraumaType       ON rbTraumaType.id = Diagnosis.traumaType_id
WHERE
%s
GROUP BY MKB, MKBEx, traumaType
    """

    registeredInPeriod = params.get('registeredInPeriod', False)
    begDate            = params.get('begDate', QDate())
    endDate            = params.get('endDate', QDate())
    eventPurposeId     = params.get('eventPurposeId', None)
    eventTypeId        = params.get('eventTypeId', None)
    orgStructureId     = params.get('orgStructureId', None)
    personId           = params.get('personId', None)
    sex                = params.get('sex', 0)
    ageFrom            = params.get('ageFrom', 0)
    ageTo              = params.get('ageTo', 150)
    socStatusClassId   = params.get('socStatusClassId', None)
    socStatusTypeId    = params.get('socStatusTypeId', None)
    onlyFirstTime      = params.get('onlyFirstTime', False)
    notNullTraumaType  = params.get('notNullTraumaType', False)
    accountAccomp      = params.get('accountAccomp', False)
    locality           = params.get('locality', 0)
    isPersonPost       = params.get('isPersonPost', 0)

    db = QtGui.qApp.db
    tableDiagnosis  = db.table('Diagnosis')
    tableDiseaseCharacter = db.table('rbDiseaseCharacter')
    tableClient = db.table('Client')
    tableDiagnostic = db.table('Diagnostic')
    tablePerson = db.table('Person')
    tableDiagnosisType = db.table('rbDiagnosisType')

    cond = []
    cond.append(tableDiagnosis['deleted'].eq(0))
    cond.append(tableDiagnosis['mod_id'].isNull())

#    cond.append(tableDiagnosis['traumaType_id'].isNotNull())
    cond.append(tableDiagnosis['MKB'].gt('S'))
    cond.append(tableDiagnosis['MKB'].lt('U'))

#    cond.append(db.joinOr([tableDiagnosis['setDate'].isNull(), tableDiagnosis['setDate'].le(endDate)]))
#    cond.append(db.joinOr([tableDiagnosis['endDate'].ge(begDate), tableDiseaseCharacter['code'].eq('3')]))

    if onlyFirstTime:
        cond.append(tableDiagnosis['setDate'].le(endDate))
        cond.append(tableDiagnosis['setDate'].ge(begDate))
    else:
        cond.append(db.joinOr([tableDiagnosis['setDate'].isNull(), tableDiagnosis['setDate'].lt(endDate.addDays(1))]))
        cond.append(db.joinOr([tableDiagnosis['endDate'].ge(begDate), tableDiseaseCharacter['code'].eq('3')]))

    if notNullTraumaType:
        cond.append(tableDiagnosis['traumaType_id'].isNotNull())

    diagnosticQuery = tableDiagnostic
    diagnosticCond = [ tableDiagnostic['diagnosis_id'].eq(tableDiagnosis['id']),
                       tableDiagnostic['deleted'].eq(0)
                     ]
    if registeredInPeriod:
        addDateInRange(diagnosticCond, tableDiagnostic['setDate'], begDate, endDate)
    if isPersonPost:
        tableRBPost = db.table('rbPost')
        diagnosticQuery = diagnosticQuery.innerJoin(tablePerson, tablePerson['id'].eq(tableDiagnostic['person_id']))
        diagnosticQuery = diagnosticQuery.innerJoin(tableRBPost, tableRBPost['id'].eq(tablePerson['post_id']))
        diagnosticCond.append(tablePerson['deleted'].eq(0))
        if isPersonPost == 1:
            diagnosticCond.append('''LEFT(rbPost.code, 1) IN ('1','2','3') ''')
        elif isPersonPost == 2:
            diagnosticCond.append('''LEFT(rbPost.code, 1) IN ('4','5','6','7','8','9')''')
    if personId:
        diagnosticCond.append(tableDiagnostic['person_id'].eq(personId))
    elif orgStructureId:
        if not isPersonPost:
            diagnosticQuery = diagnosticQuery.leftJoin(tablePerson, tablePerson['id'].eq(tableDiagnostic['person_id']))
            diagnosticCond.append(tablePerson['deleted'].eq(0))
        diagnosticCond.append(tablePerson['orgStructure_id'].inlist(getOrgStructureDescendants(orgStructureId)))
    else:
        if not isPersonPost:
            diagnosticQuery = diagnosticQuery.leftJoin(tablePerson, tablePerson['id'].eq(tableDiagnostic['person_id']))
            diagnosticCond.append(tablePerson['deleted'].eq(0))
        diagnosticCond.append(tablePerson['org_id'].eq(QtGui.qApp.currentOrgId()))
    if eventTypeId:
        tableEvent = db.table('Event')
        diagnosticQuery = diagnosticQuery.leftJoin(tableEvent, tableEvent['id'].eq(tableDiagnostic['event_id']))
        diagnosticCond.append(tableEvent['eventType_id'].eq(eventTypeId))
    elif eventPurposeId:
        tableEvent = db.table('Event')
        tableEventType = db.table('EventType')
        diagnosticQuery = diagnosticQuery.leftJoin(tableEvent, tableEvent['id'].eq(tableDiagnostic['event_id']))
        diagnosticQuery = diagnosticQuery.leftJoin(tableEventType, tableEventType['id'].eq(tableEvent['eventType_id']))
        diagnosticCond.append(tableEventType['purpose_id'].eq(eventPurposeId))
    cond.append(db.existsStmt(diagnosticQuery, diagnosticCond))
    if sex:
        cond.append(tableClient['sex'].eq(sex))
    if ageFrom <= ageTo:
        if isSeniors:
            # возраст отдельно для мужчин и для женщин (как в форме Э-17), используется в таблице 3000
            addManAgeCondition   = forceBool(params.get('addManAgeCondition', False))
            addWomanAgeCondition = forceBool(params.get('addWomanAgeCondition', False))
            if addManAgeCondition or addWomanAgeCondition:
                sexAgeCond = []
                if addManAgeCondition:
                    manAgeBeg = forceInt(params.get('manAgeBegValue', 60))
                    manAgeEnd = forceInt(params.get('manAgeEndValue', 150))
                    sexAgeCond.append(u'(Client.sex = 1 AND Diagnosis.endDate >= ADDDATE(Client.birthDate, INTERVAL %d YEAR) AND Diagnosis.endDate < SUBDATE(ADDDATE(Client.birthDate, INTERVAL %d YEAR),1))'
                                      % (manAgeBeg, manAgeEnd + 1))
                if addWomanAgeCondition:
                    womanAgeBeg = forceInt(params.get('womanAgeBegValue', 55))
                    womanAgeEnd = forceInt(params.get('womanAgeEndValue', 150))
                    sexAgeCond.append(u'(Client.sex = 2 AND Diagnosis.endDate >= ADDDATE(Client.birthDate, INTERVAL %d YEAR) AND Diagnosis.endDate < SUBDATE(ADDDATE(Client.birthDate, INTERVAL %d YEAR),1))'
                                      % (womanAgeBeg, womanAgeEnd + 1))
                cond.append(u'(' + u' OR '.join(sexAgeCond) + u')')
        else:
            cond.append('Diagnosis.endDate >= ADDDATE(Client.birthDate, INTERVAL %d YEAR)' % ageFrom)
            cond.append('Diagnosis.endDate < SUBDATE(ADDDATE(Client.birthDate, INTERVAL %d YEAR),1)' % (ageTo + 1))
    if socStatusTypeId:
        subStmt = ('SELECT ClientSocStatus.id FROM ClientSocStatus WHERE '
                  +'ClientSocStatus.deleted=0 AND ClientSocStatus.client_id=Client.id AND '
                  +'ClientSocStatus.socStatusType_id=%d' % socStatusTypeId)
        cond.append('EXISTS('+subStmt+')')
    elif socStatusClassId:
        subStmt = ('SELECT ClientSocStatus.id FROM ClientSocStatus WHERE '
                  +'ClientSocStatus.deleted=0 AND ClientSocStatus.client_id=Client.id AND '
                  +'ClientSocStatus.socStatusClass_id=%d' % socStatusClassId)
        cond.append('EXISTS('+subStmt+')')
    if not accountAccomp:
        cond.append(tableDiagnosisType['code'].inlist(['1', '2', '4']))
    if locality:
        # 1: горожане, isClientVillager == 0 или NULL
        # 2: сельские жители, isClientVillager == 1
        cond.append('IFNULL(isClientVillager(Client.id), 0) = %d' % (locality-1))
    return db.query(stmt % db.joinAnd(cond))


mapAdultTraumaTypeToColumns = {
'01' : [0, 11, 20],    # Промышленная
'04' : [1, 11, 20],    # Сельскохозяйственная
'02' : [4, 11, 20],    # Строительная
'03' : [2, 3, 11, 20], # Дорожно-транспортная
'05' : [4, 11, 20],    # Прочая
'06' : [5, 11, 20],    # Бытовая
'07' : [6, 11, 20],    # Уличная
'08' : [7, 8, 11, 20], # Дорожно-транспортная
#9 Школьная
'10' : [9, 11, 20],     # Спортивная
'12' : [11, 20, 21, 22],# Т.а.
'11' : [10, 11, 20],    # Прочая не Пр.
''   : [11, 20]         # Всего + Прочая ост.
}

mapChildTraumaTypeToColumns = {
'06' : [12, 19, 20],    # Бытовая
'07' : [13, 19, 20],    # Уличная
'03' : [14, 15, 19, 20],# Дорожно-транспортная
'08' : [14, 15, 19, 20],# Дорожно-транспортная
'09' : [16, 19, 20],    # Школьная
'10' : [17, 19, 20],     # Спортивная
'12' : [19, 20, 21, 23], # Т.а.
''   : [18, 19, 20]     # Прочая
}

# столбики -
# взрослые
# 0 в промышленности
# 1 в с/х
# 2 транспортные - всего
# 3 транспортные - в т.ч. а/дор
# 4 прочие
# 5 бытовые
# 6 уличные
# 7 транспортные - всего
# 8 транспортные - в т.ч. а/дор
# 9 спортивные
#10  прочие
#11  итого
# дети и подростки
#12 бытовые
#13 уличные
#14 транспортные - всего
#15 транспортные - в т.ч. а/дор
#16 школьные
#17 спортивные
#18 прочие
#19 итого
#20 всего
#21 т.а.
#22 т.а. - взрослые
#23 т.а. - дети


class CStatReportF57(CReport):
    def __init__(self, parent):
        CReport.__init__(self, parent)
        self.setTitle(u'Сведения о травмах, отравлениях и др. (Ф57)')


    def getDefaultParams(self):
        result = CReport.getDefaultParams(self)
        result['onlyFirstTime'] = True
        result['notNullTraumaType'] = False
        return result


    def getSetupDialog(self, parent):
        result = CReportAcuteInfectionsSetupDialog(parent)
        result.setMKBFilterEnabled(False)
        result.setAccountAccompEnabled(True)
        result.setOnlyFirstTimeEnabled(True)
        result.setNotNullTraumaTypeEnabled(True)
        result.setTitle(self.title())
        return result


    def build(self, params):
        mapMainRows = createMapCodeToRowIdx( [row[1] for row in MainRows if row[1]] )
        rowSize = 24
        reportMainData = [ [0]*rowSize for row in xrange(len(MainRows)*2) ]
        query = selectData(params)
        while query.next():
            record   = query.record()
            sickCount = forceInt(record.value('sickCount'))
            MKB   = normalizeMKB(forceString(record.value('MKB')))
            sex   = forceInt(record.value('sex'))
            adult = forceBool(record.value('adult'))
            traumaType  = forceString(record.value('traumaType'))
            mapTraumaTypeToColumns = mapAdultTraumaTypeToColumns if adult else mapChildTraumaTypeToColumns
            columns = mapTraumaTypeToColumns.get(traumaType, None)
            if not columns:
                columns = mapTraumaTypeToColumns['']
                mapTraumaTypeToColumns[traumaType] = columns
            baseIndex = (0 if sex == 1 else 1)
            rows = mapMainRows.get(MKB, [])
            for row in rows:
                reportLine = reportMainData[baseIndex+row*2]
                for column in columns:
                    reportLine[column] += sickCount
        # now text
        doc = QtGui.QTextDocument()
        cursor = QtGui.QTextCursor(doc)
#        cursor.setCharFormat(CReportBase.ReportTitle)
#        cursor.insertText(u'Сведения о травмах, отравлениях и некоторых других последствиях воздействия внешних причин (Ф57)')
#        cursor.insertBlock()
#        cursor.setCharFormat(CReportBase.ReportBody)
#        cursor.insertText(u'за период с %s по %s' % (forceString(begDate), forceString(endDate)))
#        cursor.insertBlock()
        cursor.setCharFormat(CReportBase.ReportTitle)
        cursor.insertText(self.title())
        cursor.insertBlock()
        self.dumpParams(cursor, params)
        cursor.insertBlock()
        tableColumns = [
            ('15%', [u'Травмы, отравления и некоторые другие последствия воздействия внешних причин',            u'', u'', u'',       u'1' ], CReportBase.AlignLeft),
            ('15%', [u'Код по МКБ X',                               u'',                             u'',                  u'',       u'2' ], CReportBase.AlignLeft),
            ( '3%', [u'Пол',                                        u'',                             u'',                  u'',       u'3' ], CReportBase.AlignCenter),
            ( '3%', [u'№ стр.',                                     u'',                             u'',                  u'',       u'4' ], CReportBase.AlignRight),
            ( '3%', [u'У взрослых (18 лет и старше)',               u'связанные с производством',    u'пром',              u'',       u'5' ], CReportBase.AlignRight),
            ( '3%', [u'',                                           u'',                             u'с/х',               u'',       u'6' ], CReportBase.AlignRight),
            ( '3%', [u'',                                           u'',                             u'трансп.',           u'вс',     u'7' ], CReportBase.AlignRight),
            ( '3%', [u'',                                           u'',                             u'',                  u'авт',    u'8' ], CReportBase.AlignRight),
            ( '3%', [u'',                                           u'',                             u'пр',                u'',       u'9' ], CReportBase.AlignRight),
            ( '3%', [u'',                                           u'быт',                          u'',                  u'',       u'10'], CReportBase.AlignRight),
            ( '3%', [u'',                                           u'не связанные с производством', u'ул',                u'',       u'11'], CReportBase.AlignRight),
            ( '3%', [u'',                                           u'',                             u'трансп.',           u'вс',     u'12'], CReportBase.AlignRight),
            ( '3%', [u'',                                           u'',                             u'',                  u'авт',    u'13'], CReportBase.AlignRight),
            ( '3%', [u'',                                           u'',                             u'спорт',             u'',       u'14'], CReportBase.AlignRight),
            ( '3%', [u'',                                           u'',                             u'пр',                u'',       u'15'], CReportBase.AlignRight),
            ( '3%', [u'',                                           u'ИТОГО',                        u'',                  u'',       u'16'], CReportBase.AlignRight),
            ( '3%', [u'У детей (0 - 17 лет включительно)',          u'быт',                          u'',                  u'',       u'17'], CReportBase.AlignRight),
            ( '3%', [u'',                                           u'ул',                           u'',                  u'',       u'18'], CReportBase.AlignRight),
            ( '3%', [u'',                                           u'трансп.',                      u'вс',                u'',       u'19'], CReportBase.AlignRight),
            ( '3%', [u'',                                           u'',                             u'авт',               u'',       u'20'], CReportBase.AlignRight),
            ( '3%', [u'',                                           u'шк',                           u'',                  u'',       u'21'], CReportBase.AlignRight),
            ( '3%', [u'',                                           u'спорт',                        u'',                  u'',       u'22'], CReportBase.AlignRight),
            ( '3%', [u'',                                           u'пр',                           u'',                  u'',       u'23'], CReportBase.AlignRight),
            ( '3%', [u'',                                           u'ИТОГО',                        u'',                  u'',       u'24'], CReportBase.AlignRight),
            ( '3%', [u'ВСЕГО',                                      u'',                             u'',                  u'',       u'25'], CReportBase.AlignRight),
            ( '3%', [u'Из гр.25',                                   u'в рез. терр. дей-\nствий',     u'',                  u'',       u'26'], CReportBase.AlignRight),
            ( '3%', [u'Из гр.26',                                   u'у взро-\nслых',                u'',                  u'',       u'27'], CReportBase.AlignRight),
            ( '3%', [u'',                                           u'у детей',                      u'',                  u'',       u'28'], CReportBase.AlignRight),
            ]
        table = createTable(cursor, tableColumns)
        table.mergeCells(0, 0, 4, 1) # п.н.
        table.mergeCells(0, 1, 4, 1) # мкб
        table.mergeCells(0, 2, 4, 1) # пол
        table.mergeCells(0, 3, 4, 1) # N
        table.mergeCells(0, 4, 1,12) # взрослые
        table.mergeCells(1, 4, 1, 5) # произв.
        table.mergeCells(2, 4, 2, 1) # пром
        table.mergeCells(2, 5, 2, 1) # сх
        table.mergeCells(2, 6, 1, 2) # тр
        table.mergeCells(2, 8, 2, 1) # проч
        table.mergeCells(1, 9, 3, 1) # быт
        table.mergeCells(1,10, 1, 5) # непроизв.
        table.mergeCells(2,10, 2, 1) # ул
        table.mergeCells(2,11, 1, 2) # тр
        table.mergeCells(2,13, 2, 1) # сп
        table.mergeCells(2,14, 2, 1) # пр
        table.mergeCells(1,15, 3, 1) # итого
        table.mergeCells(0,16, 1, 8) # дети
        table.mergeCells(1,16, 3, 1) # быт
        table.mergeCells(1,17, 3, 1) # ул
        table.mergeCells(1,18, 1, 2) # трансп
        table.mergeCells(2,18, 2, 1) # всего
        table.mergeCells(2,19, 2, 1) # авт
        table.mergeCells(1,20, 3, 1) # шк
        table.mergeCells(1,21, 3, 1) # сп
        table.mergeCells(1,22, 3, 1) # пр
        table.mergeCells(1,23, 3, 1) # итого
        table.mergeCells(0,24, 4, 1) # ВСЕГО
        table.mergeCells(1,25, 3, 1) # т.а.
        table.mergeCells(0,26, 1, 2) # т.а. - по возр.
        table.mergeCells(1,26, 3, 1) # т.а. - взрослые
        table.mergeCells(1,27, 3, 1) # т.а. - дети
        for row, rowDescr in enumerate(MainRows):
            man   = table.addRow()
            woman = table.addRow()
            table.setText(man, 0, rowDescr[0])
            table.setText(man, 1, rowDescr[1])
            table.mergeCells(man, 0, 2, 1) # п.н.
            table.mergeCells(man, 1, 2, 1) # мкб
            table.setText(man,   2, u'М')
            table.setText(man,   3, row*2+1)
            reportLine = reportMainData[row*2]
            for column in xrange(rowSize):
                table.setText(man, 4+column, reportLine[column])
            table.setText(woman,   2, u'Ж')
            table.setText(woman,   3, row*2+2)
            reportLine = reportMainData[row*2+1]
            for column in xrange(rowSize):
                table.setText(woman, 4+column, reportLine[column])
        return doc


class CStatReportF57_1000(CStatReport):
    def __init__(self, parent):
        CStatReport.__init__(self, parent)
        self.setTitle(u'1000. Травмы по характеру и соответствующие им внешние причины у детей (0 - 17 лет включительно). (Ф57)')
        self.pageFormat = CPageFormat(pageSize=CPageFormat.A4, orientation=CPageFormat.Landscape)


    def getDefaultParams(self):
        result = CStatReport.getDefaultParams(self)
        result['onlyFirstTime'] = True
        result['notNullTraumaType'] = False
        result['ageFrom'] = 0
        result['ageTo'] = 17
        return result


    def getSetupDialog(self, parent):
        result = CReportAcuteInfectionsSetupDialog(parent)
        result.setAGE(0, 17)
        result.setMKBFilterEnabled(False)
        result.setAccountAccompEnabled(True)
        result.setOnlyFirstTimeEnabled(True)
        result.setNotNullTraumaTypeEnabled(True)
        result.setTitle(self.title())
        return result


    def build(self, params):
        rowSize1000_1 = 10
        rowSize1000_2 = 9
        rowSize1000 = rowSize1000_1 + rowSize1000_2

        mapRows1000 = createMapCodeToRowIdx(substituteDiagRanges( [row[1] for row in Rows1000] ))
        mapCols1000 = createMapCodeToRowIdx(substituteDiagRanges( [col[0] for col in Columns1000] ))
        reportData1000 = [ [0]*rowSize1000 for _ in xrange(len(Rows1000)) ]

        query = selectDataNew(params)
        while query.next():
            record   = query.record()
            sickCount = forceInt(record.value('sickCount'))
            MKB   = normalizeMKB(forceString(record.value('MKB')))
            MKBEx = normalizeMKB(forceString(record.value('MKBEx')))
            rows = mapRows1000.get(MKB, [])
            columns = mapCols1000.get(MKBEx, [])
            if isMKBExcluded(MKB):
                continue
            for row in rows:
                reportLine = reportData1000[row]
                for column in columns:
                    reportLine[column] += sickCount
        
        reportData1000_1 = []
        reportData1000_2 = []
        for reportLine in reportData1000:
            reportLine1000_1, reportLine1000_2 = reportLine[:rowSize1000_1], reportLine[rowSize1000_1:]
            reportData1000_1.append(reportLine1000_1)
            reportData1000_2.append(reportLine1000_2)

        doc = QtGui.QTextDocument()
        cursor = QtGui.QTextCursor(doc)

        cursor.setCharFormat(CReportBase.ReportTitle)
        cursor.insertText(u'Раздел 1. Травмы по характеру и соответствующие им внешние причины у детей (0-17 лет включительно), единица')
        cursor.insertBlock()
        cursor.setCharFormat(CReportBase.ReportBody)
        self.dumpParams(cursor, params)

        table = self.createTable(cursor, '(1000)', u'', (
            (u'Травмы, отравления и некоторые другие последствия воздействия внешних причин (Класс XIX МКБ-10)', '1', '12.5%', CReportBase.AlignLeft),
            (u'Код по МКБ-10', '2', '7.5%', CReportBase.AlignLeft),
            (u'№ строки', '3', '5%', CReportBase.AlignCenter),
            (u'Внешние причины заболеваемости и смертности (Класс ХХ МКБ-10)', (
                (u'Внешние причины заболевае-мости и смертности, всего', Columns1000[0]),
                (u'Транспортные несчастные случаи (V01-V99)', (
                    (u'Всего', Columns1000[1]),
                    (u'из них: дорожно-транспортные несчастные случаи', Columns1000[2]),
                )),
                (u'Другие внешние причины (W00-X59)', (
                    (u'Всего', Columns1000[3]),
                    (u'из них:', (
                        (u'падения', Columns1000[4]),
                        (u'случайное утопление', Columns1000[5]),
                        (u'воздействие дыма, огня и пламени', Columns1000[6]),
                        (u'случайное отравление', Columns1000[7]),
                    )),
                    (u'из гр.11:', (
                        (u'наркотиками', Columns1000[8]),
                        (u'алкоголем', Columns1000[9]),
                    )),
                )),
            )),
        ), Rows1000, reportData1000_1)
        cursor.movePosition(QtGui.QTextCursor.End)
        cursor.insertBlock()

        table = self.createTable(cursor, u'(1000) (продолжение)', u'', (
            (u'Травмы, отравления и некоторые другие последствия воздействия внешних причин (Класс XIX МКБ-10)', '1', '12.5%', CReportBase.AlignLeft),
            (u'Код по МКБ-10', '2', '7.5%', CReportBase.AlignLeft),
            (u'№ строки', '3', '5%', CReportBase.AlignCenter),
            (u'Внешние причины заболеваемости и смертности (Класс ХХ МКБ-10)', (
                (u'Преднамеренное самоповреждение (Х60-Х84)', (
                    (u'Всего', Columns1000[10]),
                    (u'из них:', (
                        (u'наркотиками', Columns1000[11]),
                        (u'алкоголем', Columns1000[12]),
                    )),
                )),
                (u'Нападение', Columns1000[13]),
                (u'Повреждение с неопределенными намерениями', Columns1000[14]),
                (u'Действия, предусмотренные законом, военные операции и терроризм', Columns1000[15]),
                (u'из гр. 19: военные операции', Columns1000[16]),
                (u'Осложнения терапевтических и хирургических вмешательств', Columns1000[17]),
                (u'Последствия воздействия внешних причин заболеваемости и смертности', Columns1000[18]),
            )),
        ), Rows1000, reportData1000_2)

        return doc


class CStatReportF57_2000(CStatReport):
    def __init__(self, parent):
        CStatReport.__init__(self, parent)
        self.setTitle(u'2000. Травмы по характеру и соответствующие им внешние причины у взрослых (18 лет и старше). (Ф57)')
        self.pageFormat = CPageFormat(pageSize=CPageFormat.A4, orientation=CPageFormat.Landscape)


    def getDefaultParams(self):
        result = CStatReport.getDefaultParams(self)
        result['onlyFirstTime'] = True
        result['notNullTraumaType'] = False
        result['ageFrom'] = 18
        result['ageTo'] = 150
        return result


    def getSetupDialog(self, parent):
        result = CReportAcuteInfectionsSetupDialog(parent)
        result.setAGE(18, 150)
        result.setMKBFilterEnabled(False)
        result.setAccountAccompEnabled(True)
        result.setOnlyFirstTimeEnabled(True)
        result.setNotNullTraumaTypeEnabled(True)
        result.setTitle(self.title())
        return result


    def build(self, params):
        rowSize2000_1 = 10
        rowSize2000_2 = 9
        rowSize2000 = rowSize2000_1 + rowSize2000_2

        mapRows2000 = createMapCodeToRowIdx(substituteDiagRanges( [row[1] for row in Rows2000] ))
        mapCols2000 = createMapCodeToRowIdx(substituteDiagRanges( [col[0] for col in Columns2000] ))
        reportData2000 = [ [0]*rowSize2000 for _ in xrange(len(Rows2000)) ]

        query = selectDataNew(params)
        while query.next():
            record   = query.record()
            sickCount = forceInt(record.value('sickCount'))
            MKB   = normalizeMKB(forceString(record.value('MKB')))
            MKBEx = normalizeMKB(forceString(record.value('MKBEx')))
            rows = mapRows2000.get(MKB, [])
            columns = mapCols2000.get(MKBEx, [])
            if isMKBExcluded(MKB):
                continue
            for row in rows:
                reportLine = reportData2000[row]
                for column in columns:
                    reportLine[column] += sickCount
        
        reportData2000_1 = []
        reportData2000_2 = []
        for reportLine in reportData2000:
            reportLine2000_1, reportLine2000_2 = reportLine[:rowSize2000_1], reportLine[rowSize2000_1:]
            reportData2000_1.append(reportLine2000_1)
            reportData2000_2.append(reportLine2000_2)

        doc = QtGui.QTextDocument()
        cursor = QtGui.QTextCursor(doc)

        cursor.setCharFormat(CReportBase.ReportTitle)
        cursor.insertText(u'Раздел 2. Травмы по характеру и соответствующие им внешние причины у взрослых (18 лет и старше), единица')
        cursor.insertBlock()
        cursor.setCharFormat(CReportBase.ReportBody)
        self.dumpParams(cursor, params)

        table = self.createTable(cursor, '(2000)', u'', (
            (u'Травмы, отравления и некоторые другие последствия воздействия внешних причин (Класс XIX МКБ-10)', '1', '12.5%', CReportBase.AlignLeft),
            (u'Код по МКБ-10', '2', '7.5%', CReportBase.AlignLeft),
            (u'№ строки', '3', '5%', CReportBase.AlignCenter),
            (u'Внешние причины заболеваемости и смертности (Класс ХХ МКБ-10)', (
                (u'Внешние причины заболевае-мости и смертности, всего', Columns2000[0]),
                (u'Транспортные несчастные случаи (V01-V99)', (
                    (u'Всего', Columns2000[1]),
                    (u'из них: дорожно-транспортные несчастные случаи', Columns2000[2]),
                )),
                (u'Другие внешние причины (W00-X59)', (
                    (u'Всего', Columns2000[3]),
                    (u'из них:', (
                        (u'падения', Columns2000[4]),
                        (u'случайное утопление', Columns2000[5]),
                        (u'воздействие дыма, огня и пламени', Columns2000[6]),
                        (u'случайное отравление', Columns2000[7]),
                    )),
                    (u'из гр.11:', (
                        (u'наркотиками', Columns2000[8]),
                        (u'алкоголем', Columns2000[9]),
                    )),
                )),
            )),
        ), Rows2000, reportData2000_1)
        cursor.movePosition(QtGui.QTextCursor.End)
        cursor.insertBlock()

        table = self.createTable(cursor, u'(2000) (продолжение)', u'', (
            (u'Травмы, отравления и некоторые другие последствия воздействия внешних причин (Класс XIX МКБ-10)', '1', '12.5%', CReportBase.AlignLeft),
            (u'Код по МКБ-10', '2', '7.5%', CReportBase.AlignLeft),
            (u'№ строки', '3', '5%', CReportBase.AlignCenter),
            (u'Внешние причины заболеваемости и смертности (Класс ХХ МКБ-10)', (
                (u'Преднамеренное самоповреждение (Х60-Х84)', (
                    (u'Всего', Columns2000[10]),
                    (u'из них:', (
                        (u'наркотиками', Columns2000[11]),
                        (u'алкоголем', Columns2000[12]),
                    )),
                )),
                (u'Нападение', Columns2000[13]),
                (u'Повреждение с неопределенными намерениями', Columns2000[14]),
                (u'Действия, предусмотренные законом, военные операции и терроризм', Columns2000[15]),
                (u'из гр. 19: военные операции', Columns2000[16]),
                (u'Осложнения терапевтических и хирургических вмешательств', Columns2000[17]),
                (u'Последствия воздействия внешних причин заболеваемости и смертности', Columns2000[18]),
            )),
        ), Rows2000, reportData2000_2)

        return doc


class CStatReportF57_3000(CStatReport):
    def __init__(self, parent):
        CStatReport.__init__(self, parent)
        self.setTitle(u'3000. Травмы по характеру и соответствующие им внешние причины у взрослых старше трудоспособного возраста. (Ф57)')
        self.pageFormat = CPageFormat(pageSize=CPageFormat.A4, orientation=CPageFormat.Landscape)


    def getDefaultParams(self):
        result = CStatReport.getDefaultParams(self)
        result['onlyFirstTime'] = True
        result['notNullTraumaType'] = False
        result['ageFrom'] = 55
        result['ageTo'] = 150
        return result


    def getSetupDialog(self, parent):
        result = CStatReportF57SeniorSetupDialog(parent)
        result.setAGE(55, 150)
        result.setMKBFilterEnabled(False)
        result.setAccountAccompEnabled(True)
        result.setOnlyFirstTimeEnabled(True)
        result.setNotNullTraumaTypeEnabled(True)
        result.setTitle(self.title())
        return result


    def build(self, params):
        rowSize3000_1 = 10
        rowSize3000_2 = 9
        rowSize3000 = rowSize3000_1 + rowSize3000_2

        mapRows3000 = createMapCodeToRowIdx(substituteDiagRanges( [row[1] for row in Rows3000] ))
        mapCols3000 = createMapCodeToRowIdx(substituteDiagRanges( [col[0] for col in Columns3000] ))
        reportData3000 = [ [0]*rowSize3000 for _ in xrange(len(Rows3000)) ]

        query = selectDataNew(params, isSeniors=True)
        while query.next():
            record   = query.record()
            sickCount = forceInt(record.value('sickCount'))
            MKB   = normalizeMKB(forceString(record.value('MKB')))
            MKBEx = normalizeMKB(forceString(record.value('MKBEx')))
            rows = mapRows3000.get(MKB, [])
            columns = mapCols3000.get(MKBEx, [])
            if isMKBExcluded(MKB):
                continue
            for row in rows:
                reportLine = reportData3000[row]
                for column in columns:
                    reportLine[column] += sickCount
        
        reportData3000_1 = []
        reportData3000_2 = []
        for reportLine in reportData3000:
            reportLine3000_1, reportLine3000_2 = reportLine[:rowSize3000_1], reportLine[rowSize3000_1:]
            reportData3000_1.append(reportLine3000_1)
            reportData3000_2.append(reportLine3000_2)

        doc = QtGui.QTextDocument()
        cursor = QtGui.QTextCursor(doc)

        cursor.setCharFormat(CReportBase.ReportTitle)
        cursor.insertText(u'Раздел 3. Травмы по характеру и соответствующие им внешние причины у взрослых старше трудоспособного возраста, единица')
        cursor.insertBlock()
        cursor.setCharFormat(CReportBase.ReportBody)
        self.dumpParams(cursor, params)

        table = self.createTable(cursor, '(3000)', u'', (
            (u'Травмы, отравления и некоторые другие последствия воздействия внешних причин (Класс XIX МКБ-10)', '1', '12.5%', CReportBase.AlignLeft),
            (u'Код по МКБ-10', '2', '7.5%', CReportBase.AlignLeft),
            (u'№ строки', '3', '5%', CReportBase.AlignCenter),
            (u'Внешние причины заболеваемости и смертности (Класс ХХ МКБ-10)', (
                (u'Внешние причины заболевае-мости и смертности, всего', Columns3000[0]),
                (u'Транспортные несчастные случаи (V01-V99)', (
                    (u'Всего', Columns3000[1]),
                    (u'из них: дорожно-транспортные несчастные случаи', Columns3000[2]),
                )),
                (u'Другие внешние причины (W00-X59)', (
                    (u'Всего', Columns3000[3]),
                    (u'из них:', (
                        (u'падения', Columns3000[4]),
                        (u'случайное утопление', Columns3000[5]),
                        (u'воздействие дыма, огня и пламени', Columns3000[6]),
                        (u'случайное отравление', Columns3000[7]),
                    )),
                    (u'из гр.11:', (
                        (u'наркотиками', Columns3000[8]),
                        (u'алкоголем', Columns3000[9]),
                    )),
                )),
            )),
        ), Rows3000, reportData3000_1)
        cursor.movePosition(QtGui.QTextCursor.End)
        cursor.insertBlock()

        table = self.createTable(cursor, u'(3000) (продолжение)', u'', (
            (u'Травмы, отравления и некоторые другие последствия воздействия внешних причин (Класс XIX МКБ-10)', '1', '12.5%', CReportBase.AlignLeft),
            (u'Код по МКБ-10', '2', '7.5%', CReportBase.AlignLeft),
            (u'№ строки', '3', '5%', CReportBase.AlignCenter),
            (u'Внешние причины заболеваемости и смертности (Класс ХХ МКБ-10)', (
                (u'Преднамеренное самоповреждение (Х60-Х84)', (
                    (u'Всего', Columns3000[10]),
                    (u'из них:', (
                        (u'наркотиками', Columns3000[11]),
                        (u'алкоголем', Columns3000[12]),
                    )),
                )),
                (u'Нападение', Columns3000[13]),
                (u'Повреждение с неопределенными намерениями', Columns3000[14]),
                (u'Действия, предусмотренные законом, военные операции и терроризм', Columns3000[15]),
                (u'из гр. 19: военные операции', Columns3000[16]),
                (u'Осложнения терапевтических и хирургических вмешательств', Columns3000[17]),
                (u'Последствия воздействия внешних причин заболеваемости и смертности', Columns3000[18]),
            )),
        ), Rows3000, reportData3000_2)

        return doc


class CStatReportF57SeniorSetupDialog(CReportAcuteInfectionsSetupDialog):
    u"""Настройки Ф57 таблица 3000: возраст отдельно для мужчин и для женщин (как в форме Э-17)"""

    def __init__(self, parent=None):
        CReportAcuteInfectionsSetupDialog.__init__(self, parent)

        self.frmSexAge = QtGui.QFrame(self)
        self.frmSexAge.setFrameShape(QtGui.QFrame.NoFrame)
        hbox = QtGui.QHBoxLayout(self.frmSexAge)
        hbox.setContentsMargins(0, 0, 0, 0)

        self.chkManAge = QtGui.QCheckBox(u'Мужчины', self.frmSexAge)
        self.spnManAgeBeg = QtGui.QSpinBox(self.frmSexAge)
        self.spnManAgeBeg.setMaximum(150)
        self.spnManAgeBeg.setValue(60)
        self.spnManAgeEnd = QtGui.QSpinBox(self.frmSexAge)
        self.spnManAgeEnd.setMaximum(150)
        self.spnManAgeEnd.setValue(150)

        self.chkWomanAge = QtGui.QCheckBox(u'Женщины', self.frmSexAge)
        self.spnWomanAgeBeg = QtGui.QSpinBox(self.frmSexAge)
        self.spnWomanAgeBeg.setMaximum(150)
        self.spnWomanAgeBeg.setValue(55)
        self.spnWomanAgeEnd = QtGui.QSpinBox(self.frmSexAge)
        self.spnWomanAgeEnd.setMaximum(150)
        self.spnWomanAgeEnd.setValue(150)

        hbox.addWidget(self.chkManAge)
        hbox.addWidget(QtGui.QLabel(u'с', self.frmSexAge))
        hbox.addWidget(self.spnManAgeBeg)
        hbox.addWidget(QtGui.QLabel(u'по', self.frmSexAge))
        hbox.addWidget(self.spnManAgeEnd)
        hbox.addSpacing(12)
        hbox.addWidget(self.chkWomanAge)
        hbox.addWidget(QtGui.QLabel(u'с', self.frmSexAge))
        hbox.addWidget(self.spnWomanAgeBeg)
        hbox.addWidget(QtGui.QLabel(u'по', self.frmSexAge))
        hbox.addWidget(self.spnWomanAgeEnd)
        hbox.addItem(QtGui.QSpacerItem(21, 20, QtGui.QSizePolicy.Expanding, QtGui.QSizePolicy.Minimum))

        self.lblSexAge = QtGui.QLabel(u'Возраст по полу', self)
        self.gridLayout.addWidget(self.lblSexAge, 25, 0, 1, 1)
        self.gridLayout.addWidget(self.frmSexAge, 25, 1, 1, 4)

        self.chkManAge.toggled.connect(self.spnManAgeBeg.setEnabled)
        self.chkManAge.toggled.connect(self.spnManAgeEnd.setEnabled)
        self.chkWomanAge.toggled.connect(self.spnWomanAgeBeg.setEnabled)
        self.chkWomanAge.toggled.connect(self.spnWomanAgeEnd.setEnabled)
        self.spnManAgeBeg.setEnabled(False)
        self.spnManAgeEnd.setEnabled(False)
        self.spnWomanAgeBeg.setEnabled(False)
        self.spnWomanAgeEnd.setEnabled(False)


    def setSexAgeEnabled(self, value):
        self.lblSexAge.setVisible(value)
        self.frmSexAge.setVisible(value)


    def setSexAge(self, manBeg, manEnd, womanBeg, womanEnd, checkMan=False, checkWoman=False):
        self.spnManAgeBeg.setValue(manBeg)
        self.spnManAgeEnd.setValue(manEnd)
        self.spnWomanAgeBeg.setValue(womanBeg)
        self.spnWomanAgeEnd.setValue(womanEnd)
        self.chkManAge.setChecked(checkMan)
        self.chkWomanAge.setChecked(checkWoman)


    def setParams(self, params):
        CReportAcuteInfectionsSetupDialog.setParams(self, params)
        self.spnManAgeBeg.setValue(params.get('manAgeBegValue', 60))
        self.spnManAgeEnd.setValue(params.get('manAgeEndValue', 150))
        self.spnWomanAgeBeg.setValue(params.get('womanAgeBegValue', 55))
        self.spnWomanAgeEnd.setValue(params.get('womanAgeEndValue', 150))
        self.chkManAge.setChecked(bool(params.get('addManAgeCondition', False)))
        self.chkWomanAge.setChecked(bool(params.get('addWomanAgeCondition', False)))


    def params(self):
        result = CReportAcuteInfectionsSetupDialog.params(self)
        if self.chkManAge.isChecked():
            result['addManAgeCondition'] = 1
        if self.chkWomanAge.isChecked():
            result['addWomanAgeCondition'] = 1
        result['manAgeBegValue'] = self.spnManAgeBeg.value()
        result['manAgeEndValue'] = self.spnManAgeEnd.value()
        result['womanAgeBegValue'] = self.spnWomanAgeBeg.value()
        result['womanAgeEndValue'] = self.spnWomanAgeEnd.value()
        return result
