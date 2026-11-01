import 'dart:typed_data';

import 'package:pdf/pdf.dart';
import 'package:pdf/widgets.dart' as pw;
import 'package:printing/printing.dart';
import 'package:flutter/services.dart' show rootBundle;

import '../data/mock_data.dart';

abstract final class PdfReportService {
  static Future<Uint8List> build(Inspection inspection, {String? inspector}) =>
      inspection.type == InspectionType.image
      ? _buildMl(inspection)
      : _buildGas(inspection, inspector: inspector);

  static Future<void> generateAndShare(
    Inspection inspection, {
    String? inspector,
  }) async {
    final bytes = await build(inspection, inspector: inspector);
    await Printing.sharePdf(
      bytes: bytes,
      filename: '${inspection.id.toLowerCase()}-report.pdf',
    );
  }

  static pw.Widget _header(String title) => pw.Column(
    children: [
      pw.Text(
        'CEPA',
        style: pw.TextStyle(fontSize: 22, fontWeight: pw.FontWeight.bold),
      ),
      pw.Text(
        'FROM FIELD TO FAIR GRADE',
        style: const pw.TextStyle(fontSize: 10, color: PdfColors.grey700),
      ),
      pw.SizedBox(height: 16),
      pw.Align(
        alignment: pw.Alignment.centerLeft,
        child: pw.Text(
          title,
          style: pw.TextStyle(fontSize: 16, fontWeight: pw.FontWeight.bold),
        ),
      ),
      pw.SizedBox(height: 8),
    ],
  );

  static String _date(DateTime value) =>
      '${value.day.toString().padLeft(2, '0')} / '
      '${value.month.toString().padLeft(2, '0')} / ${value.year} '
      '${value.hour.toString().padLeft(2, '0')}:${value.minute.toString().padLeft(2, '0')}';
  static pw.Widget _section(
    String title,
    List<List<String>> rows, {
    List<String>? headers,
  }) => pw.Column(
    crossAxisAlignment: pw.CrossAxisAlignment.start,
    children: [
      pw.SizedBox(height: 7),
      pw.Text(
        title,
        style: pw.TextStyle(fontSize: 14, fontWeight: pw.FontWeight.bold),
      ),
      pw.SizedBox(height: 5),
      pw.TableHelper.fromTextArray(
        headers: headers,
        data: rows,
        headerDecoration: const pw.BoxDecoration(color: PdfColors.grey300),
        headerStyle: pw.TextStyle(fontWeight: pw.FontWeight.bold),
        cellStyle: const pw.TextStyle(fontSize: 9),
        cellPadding: const pw.EdgeInsets.all(4),
        border: pw.TableBorder.all(color: PdfColors.grey400, width: .5),
      ),
    ],
  );

  static Future<Uint8List> _buildMl(Inspection inspection) async {
    if (inspection.detectedOnions.isEmpty) {
      throw StateError(
        'Image inspection ${inspection.id} has no onion result.',
      );
    }
    final onions = inspection.detectedOnions;
    final batch = inspection.batch;
    final theme = await _theme();
    final document = pw.Document(
      title: 'Onion Quality Assessment - ${inspection.id}',
      theme: theme,
    );
    document.addPage(
      pw.MultiPage(
        pageFormat: PdfPageFormat.a4,
        margin: const pw.EdgeInsets.symmetric(horizontal: 42, vertical: 28),
        build: (_) => [
          _header('ONION QUALITY ASSESSMENT REPORT'),
          _section('', [
            [
              'Report ID',
              'CEPA-ML-${inspection.id}',
              'Inspection Date',
              _date(inspection.timestamp),
            ],
            ['Scan ID', inspection.id, 'Input Type', 'Image'],
            [
              'Location',
              inspection.location,
              'Scans Completed',
              '${inspection.successfulImageCount}',
            ],
          ]),
          _section(
            '1. Batch Summary',
            [
              ['Total onions', '${batch?.total ?? onions.length}'],
              ['Grade A', '${batch?.gradeA ?? 0}'],
              ['URS', '${batch?.urs ?? 0}'],
            ],
            headers: ['Parameter', 'Result'],
          ),
          _section(
            '2. Individual Onion Results',
            [
              for (final entry in onions.asMap().entries)
                [
                  'Onion ${entry.key + 1}',
                  entry.value.grade,
                  entry.value.displaySize,
                  entry.value.sizeStatus ?? '-',
                  entry.value.defects,
                ],
            ],
            headers: ['Onion', 'Grade', 'Diameter', 'Size Status', 'Defects'],
          ),
        ],
      ),
    );
    return document.save();
  }

  static Future<Uint8List> _buildGas(
    Inspection inspection, {
    String? inspector,
  }) async {
    final gas = inspection.gas;
    if (gas == null) {
      throw StateError('Gas inspection ${inspection.id} has no gas reading.');
    }
    final theme = await _theme();
    final document = pw.Document(
      title: 'Gas Environmental Condition - ${inspection.id}',
      theme: theme,
    );
    document.addPage(
      pw.MultiPage(
        pageFormat: PdfPageFormat.a4,
        margin: const pw.EdgeInsets.symmetric(horizontal: 42, vertical: 28),
        build: (_) => [
          _header('GAS & ENVIRONMENTAL CONDITION REPORT'),
          _section('', [
            [
              'Report ID',
              'CEPA-GAS-${inspection.id}',
              'Inspection Date',
              _date(inspection.timestamp),
            ],
            ['Inspection ID', inspection.id, 'Sensor', 'MQ-135 + DHT11'],
            [
              'Inspector',
              inspector?.trim().isNotEmpty == true ? inspector!.trim() : '—',
              'Location',
              inspection.location,
            ],
          ]),
          _section(
            '1. Inspection Overview',
            [
              ['Inspection Type', 'Gas & Environmental Monitoring'],
              ['Sensor System', 'MQ-135 + DHT11'],
              ['Monitoring Status', 'Completed'],
            ],
            headers: ['Parameter', 'Result'],
          ),
          _section(
            '2. Gas Response Assessment',
            [
              [
                'MQ-135 Response Index',
                gas.gasResponse.toStringAsFixed(1),
                'Relative index',
              ],
              [
                'VOC-labelled Response Index',
                gas.vocResponse.toStringAsFixed(1),
                'Relative index',
              ],
              [
                'NH3-labelled Response Index',
                gas.nh3Response.toStringAsFixed(1),
                'Relative index',
              ],
            ],
            headers: ['Parameter', 'Reading', 'Unit'],
          ),
          _section(
            '3. Environmental Conditions',
            [
              [
                'Temperature',
                '${gas.temperature.toStringAsFixed(1)} C',
                'Recorded',
              ],
              [
                'Humidity',
                '${gas.humidity.toStringAsFixed(1)} %',
                'Retained for environment/ML',
              ],
              ['Monitoring Time', _date(gas.timestamp), 'Completed'],
            ],
            headers: ['Parameter', 'Reading', 'Status'],
          ),
          _section(
            '4. Gas Inspection Summary',
            [
              ['Gas Profile Assessment', 'Not assessed - baseline unavailable'],
              ['Onion Count', '-'],
              ['Sensor Reading Status', 'Recorded fresh Firebase reading'],
              [
                'Data Interpretation',
                'Uncalibrated relative indices - not ppm; visual confirmation required',
              ],
            ],
            headers: ['Parameter', 'Result'],
          ),
        ],
      ),
    );
    return document.save();
  }

  static Future<pw.ThemeData> _theme() async {
    final bytes = await rootBundle.load('assets/fonts/Inter.ttf');
    final font = pw.Font.ttf(bytes);
    return pw.ThemeData.withFont(base: font, bold: font);
  }
}
