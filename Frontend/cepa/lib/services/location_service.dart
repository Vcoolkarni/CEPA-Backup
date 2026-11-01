import 'package:geolocator/geolocator.dart';

abstract final class LocationService {
  static const unavailable = '—';

  static Future<String> currentLocation() async {
    try {
      if (!await Geolocator.isLocationServiceEnabled()) return unavailable;
      var permission = await Geolocator.checkPermission();
      if (permission == LocationPermission.denied) {
        permission = await Geolocator.requestPermission();
      }
      if (permission == LocationPermission.denied ||
          permission == LocationPermission.deniedForever) {
        return unavailable;
      }
      final position = await Geolocator.getCurrentPosition(
        locationSettings: const LocationSettings(
          accuracy: LocationAccuracy.medium,
          timeLimit: Duration(seconds: 10),
        ),
      );
      return '${position.latitude.toStringAsFixed(5)}, '
          '${position.longitude.toStringAsFixed(5)}';
    } catch (_) {
      return unavailable;
    }
  }
}
