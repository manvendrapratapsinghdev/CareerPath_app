import 'dart:async';
import 'package:flutter/material.dart';
import '../config/app_theme.dart';
import '../l10n/app_localizations.dart';
import '../services/network_service.dart';

/// Says above [child] that there is no internet. It takes its own space, because
/// most of the app works offline and the page's header must stay in reach.
class NetworkAwareWrapper extends StatefulWidget {
  final Widget child;
  final NetworkService networkService;

  const NetworkAwareWrapper({
    super.key,
    required this.child,
    required this.networkService,
  });

  @override
  State<NetworkAwareWrapper> createState() => _NetworkAwareWrapperState();
}

class _NetworkAwareWrapperState extends State<NetworkAwareWrapper> {
  bool _isConnected = true;
  late StreamSubscription<bool> _subscription;

  @override
  void initState() {
    super.initState();

    // Check initial connectivity
    widget.networkService.isConnected.then((connected) {
      if (mounted) {
        setState(() => _isConnected = connected);
      }
    });

    // Listen to connectivity changes
    _subscription = widget.networkService.onConnectivityChanged.listen((
      connected,
    ) {
      if (mounted) {
        setState(() => _isConnected = connected);
      }
    });
  }

  @override
  void dispose() {
    _subscription.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        if (!_isConnected)
          Material(
            color: Theme.of(context).scaffoldBackgroundColor,
            child: SafeArea(
              bottom: false,
              child: Container(
                width: double.infinity,
                color: AppColors.error,
                padding: const EdgeInsets.symmetric(
                  vertical: 8,
                  horizontal: 16,
                ),
                child: Row(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    const Icon(Icons.wifi_off, color: Colors.white, size: 18),
                    const SizedBox(width: 8),
                    Flexible(
                      child: Text(
                        AppLocalizations.of(
                          context,
                        )!.common_noInternetConnection,
                        style: const TextStyle(
                          color: Colors.white,
                          fontSize: 13,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
        Expanded(
          // Keeps the page's state when the banner comes and goes.
          key: const ValueKey('page'),
          child: MediaQuery.removePadding(
            context: context,
            removeTop: !_isConnected,
            child: widget.child,
          ),
        ),
      ],
    );
  }
}
