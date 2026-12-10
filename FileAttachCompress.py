#!/usr/bin/env python
# -*- coding: utf-8 -*-

# Пример запуска (на ТС или СП)
# cd /opt/client/ && python2 FileAttachCompress.py 10.0.0.130 3306 s11_00000 dbuser dbpassword
# Лог /root/.samson-vista/FileAttachCompress.log
# После проверить место и запустить сжатие (на сервере БД)
# mysqlcheck -o --auto-repair s11_00000 Action_FileAttach -u root -p

import logging
import os
import sys
import time
import traceback

from logging.handlers import RotatingFileHandler

from PyQt4 import QtCore, QtGui
from PyQt4.QtCore import QDir, QByteArray, QTime

from library import database
from library.Utils import anyToUnicode, forceString, forceRef


class CFileAttachCompress(QtCore.QCoreApplication):
    u""" Параметры IP_сервера, порт, имя_БД, имя_пользователя, пароль
         например: 10.2.94.17 3306 s11_23001 dbuser xxxxxxxx
    """
    def __init__(self, args):
        QtCore.QCoreApplication.__init__(self, args)
        self.db = None
        self.mainWindow = None
        self.userHasRight = lambda x: True
        self.userSpecialityId = None
        self.connectionName = 'FileAttachCompress'
        self.logLevel = 2

        if len(args) == 6:
            self.dbDriverName = 'mysql'
            self.dbServerName, self.dbServerPort, self.dbDatabaseName, self.dbUserName, self.dbPassword = args[1:6]
            self.dbServerPort = int(self.dbServerPort)
        else:
            self.dbDriverName = None
            self.dbServerName = None
            self.dbServerPort = None
            self.dbDatabaseName = None
            self.dbUserName = None
            self.dbPassword = None

        QtGui.qApp = self
        self.userId = 1
        self.font = lambda: None
        self.logDir = os.path.join(unicode(QDir.toNativeSeparators(QDir.homePath())), '.samson-vista')
        self.initLogger()

    def openDatabase(self):
        self.db = None
        self.log('INFO', u'Подключение к БД {0}:{1}, база {2}'.format(
            self.dbServerName, self.dbServerPort, self.dbDatabaseName))
        try:
            self.db = database.connectDataBase(
                self.dbDriverName,
                self.dbServerName,
                self.dbServerPort,
                self.dbDatabaseName,
                self.dbUserName,
                self.dbPassword,
                connectionName=self.connectionName
            )
            self.log('INFO', u'Подключение к БД успешно')
        except Exception as e:
            self.log('ERROR', anyToUnicode(e), 0)
            self.logCurrentException()

    def closeDatabase(self):
        if self.db:
            self.log('INFO', u'Закрытие соединения с БД')
            self.db.close()
            self.db = None

    def getLogFilePath(self):
        if not os.path.exists(self.logDir):
            os.makedirs(self.logDir)
        return os.path.join(QtGui.qApp.logDir, 'FileAttachCompress.log')

    def initLogger(self):
        formatter = logging.Formatter(
            fmt='%(asctime)s %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        handler = RotatingFileHandler(
            self.getLogFilePath(),
            maxBytes=1024 * 1024 * 50,
            backupCount=10,
            encoding='UTF-8'
        )
        handler.setFormatter(formatter)
        handler.setLevel(logging.INFO)

        logger = logging.getLogger('FileAttachCompress')
        logger.setLevel(logging.INFO)
        logger.propagate = False

        # Не добавляем повторные обработчики при повторной инициализации.
        if not logger.handlers:
            logger.addHandler(handler)
        else:
            handler.close()

        self.logger = logger

    def log(self, title, message, level=2, stack=None):
        if level <= QtGui.qApp.logLevel:
            logString = u'%s: %s' % (title, message)
            if stack:
                try:
                    logString += u'\n' + anyToUnicode(
                        ''.join(traceback.format_list(stack))
                    )
                except Exception:
                    logString += u'\nstack lost'
            self.logger.info(logString)
            # Вывод информации в командную строку
            try:
                output = logString + u'\n'
                encoding = getattr(sys.stdout, 'encoding', None) or 'utf-8'
                sys.stdout.write(output.encode(encoding, 'replace'))
                sys.stdout.flush()
            except Exception:
                pass
                
    def logException(self, exceptionType, exceptionValue, exceptionTraceback):
        title = repr(exceptionType)
        message = anyToUnicode(exceptionValue)
        self.log(title, message, 0, traceback.extract_tb(exceptionTraceback))
        sys.__excepthook__(exceptionType, exceptionValue, exceptionTraceback)

    def logCurrentException(self):
        self.logException(*sys.exc_info())

    def main(self):
        started_at = time.time()
        total_read = 0
        total_compressed = 0
        total_inserted = 0
        total_cleared = 0
        batch_number = 0

        self.log('INFO', u'========== Запуск FileAttachCompress ==========')

        try:
            if not self.dbServerName:
                self.log('ERROR', u'Не заданы параметры подключения к БД', 0)
                return

            self.openDatabase()
            if not self.db:
                self.log('ERROR', u'Обработка отменена: нет подключения к БД', 0)
                return

            import zlib

            offset = 0
            cnt = 1

            while cnt > 0:
                #current_time = QTime.currentTime()
                #if not (current_time > QTime(20, 0) or current_time < QTime(2, 0)):
                #    self.log('INFO', u'Обработка остановлена: текущее время вне интервала 20:00–02:00')
                #    break

                batch_number += 1
                batch_started_at = time.time()
                range_start = offset
                range_end = offset + 1000

                self.log('INFO', u'Партия №{0}: чтение Action_FileAttach, id {1}–{2}'.format(
                    batch_number, range_start, range_end))

                table = self.db.table('Action_FileAttach_PrintTemplate')
                table2 = self.db.table('Action_FileAttach')
                stmt = u"SELECT id, html FROM Action_FileAttach WHERE id between {0} and {1}".format(
                    range_start, range_end
                )
                query = self.db.query(stmt)

                offset += 1000
                cnt = query.size()
                total_read += cnt

                self.log('INFO', u'Партия №{0}: найдено записей — {1}'.format(batch_number, cnt))

                idlist = []
                recordList = []
                batch_compressed = 0
                batch_inserted = 0

                try:
                    while query.next():
                        record = query.record()
                        _id = forceRef(record.value('id'))
                        value = forceString(record.value('html')).encode('utf8')

                        if value:
                            compData = zlib.compress(value)
                            compRecord = table.newRecord()
                            compRecord.setValue('id', _id)
                            compRecord.setValue('html', QByteArray(compData))
                            recordList.append(compRecord)
                            idlist.append(_id)
                            batch_compressed += 1

                            if len(recordList) == 100:
                                self.db.insertRecordList(table, recordList)
                                batch_inserted += len(recordList)
                                self.log('INFO', u'Партия №{0}: записано сжатых записей — {1}'.format(
                                    batch_number, batch_inserted))
                                recordList = []

                    if recordList:
                        self.db.insertRecordList(table, recordList)
                        batch_inserted += len(recordList)

                    total_compressed += batch_compressed
                    total_inserted += batch_inserted

                    self.log('INFO', u'Партия №{0}: сжато — {1}, записано в PrintTemplate — {2}'.format(
                        batch_number, batch_compressed, batch_inserted))

                except Exception as e:
                    self.log('ERROR', u'Ошибка обработки партии №{0}: {1}'.format(
                        batch_number, anyToUnicode(e)), 0)
                    self.logCurrentException()

                if idlist:
                    try:
                        stmt2 = u"UPDATE Action_FileAttach SET html = NULL WHERE {0}".format(
                            table2['id'].inlist(idlist)
                        )
                        self.db.query(stmt2)
                        total_cleared += len(idlist)
                        self.log('INFO', u'Партия №{0}: очищено поле html у записей — {1}'.format(
                            batch_number, len(idlist)))
                    except Exception as e:
                        self.log('ERROR', u'Ошибка очистки html в партии №{0}: {1}'.format(
                            batch_number, anyToUnicode(e)), 0)
                        self.logCurrentException()

                batch_elapsed = time.time() - batch_started_at
                self.log('INFO', u'Партия №{0}: завершена за {1:.2f} сек. '
                                 u'Всего прочитано: {2}, сжато: {3}, записано: {4}, очищено: {5}'.format(
                    batch_number, batch_elapsed, total_read, total_compressed,
                    total_inserted, total_cleared
                ))

            elapsed = time.time() - started_at
            self.log('INFO', u'========== Обработка завершена ==========')
            self.log('INFO', u'ИТОГО: партий — {0}; прочитано — {1}; сжато — {2}; '
                             u'записано — {3}; очищено — {4}; время — {5:.2f} сек.'.format(
                batch_number, total_read, total_compressed, total_inserted,
                total_cleared, elapsed
            ))

        except Exception as e:
            self.log('ERROR', u'Критическая ошибка: {0}'.format(anyToUnicode(e)), 0)
            self.logCurrentException()
        finally:
            self.closeDatabase()
            self.log('INFO', u'========== Завершение FileAttachCompress ==========')


if __name__ == '__main__':
    app = CFileAttachCompress(sys.argv)
    app.main()
