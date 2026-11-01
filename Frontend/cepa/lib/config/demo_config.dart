abstract final class DemoConfig {
  static const bool useDemoSizeMeasurement = true;

  static const List<double> demoDiametersCm = [
    5.2,
    6.1,
    4.4,
    5.8,
    6.4,
    4.8,
    6.8,
    5.5,
    4.2,
    6.0,
  ];

  static const double gradeAPricePerKg = 35;
  static const double ursPricePerKg = 24;

  static double diameterMmFor(int index) =>
      demoDiametersCm[index % demoDiametersCm.length] * 10;
}
