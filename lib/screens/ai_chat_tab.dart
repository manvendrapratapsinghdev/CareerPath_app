import 'dart:math' as math;

import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../config/ai_provider_config.dart';
import '../config/app_theme.dart';
import '../controllers/ai_chat_controller.dart';
import '../controllers/live_voice_controller.dart';
import '../l10n/app_localizations.dart';
import '../models/ai_chat.dart';
import '../services/ai_chat_repository.dart';
import '../services/ai_guide_extras.dart';
import '../services/ai_voice_services.dart';
import '../services/analytics_service.dart';
import '../services/institute_catalog_service.dart';
import '../services/speech_recognition_service.dart';
import '../services/text_to_speech_service.dart';

class AiChatTab extends StatefulWidget {
  final AiChatRepository repository;
  final AnalyticsService? analyticsService;
  final ValueChanged<AiChatSource?> onOpenExplore;

  /// Tells which sources have an institute page to open.
  final InstituteCatalogService? instituteCatalog;
  final String? streamId;
  final SpeechRecognitionService? speechRecognitionService;
  final TextToSpeechService? textToSpeechService;

  /// Enables voice conversations; without it the Talk button is hidden.
  final AiVoiceServices? voiceServices;

  /// Trending starters, source deep dives and answer feedback.
  final AiGuideExtras? extras;

  /// Shown at the top of a new chat, e.g. "Good afternoon, Aarav".
  final String? greeting;

  /// The student's name, used in the spoken welcome.
  final String? studentName;

  const AiChatTab({
    super.key,
    required this.repository,
    required this.onOpenExplore,
    this.instituteCatalog,
    this.analyticsService,
    this.streamId,
    this.speechRecognitionService,
    this.textToSpeechService,
    this.voiceServices,
    this.extras,
    this.greeting,
    this.studentName,
  });

  @override
  State<AiChatTab> createState() => _AiChatTabState();
}

class _AiChatTabState extends State<AiChatTab> {
  late final AiChatController _chatController;
  late final SpeechRecognitionService _speechRecognitionService;
  late final TextToSpeechService _textToSpeechService;
  final TextEditingController _textController = TextEditingController();
  final ScrollController _scrollController = ScrollController();
  bool _isSpeechInitializing = false;
  bool _isSpeechInitialized = false;
  bool _isSpeechSessionActive = false;
  bool _isListening = false;
  int _speechSessionToken = 0;
  String _speechInputPrefix = '';
  bool _composerUsedVoiceInput = false;
  bool _lastRequestUsedVoiceInput = false;
  String? _speakingMessageId;
  LiveVoiceController? _voice;
  List<String>? _trending;
  final Map<String, bool> _feedback = {};

  final _composerFocus = FocusNode();

  // Voice turns stream into the chat above the voice strip: the student's
  // words as they speak, then the guide's reply as it is spoken.
  bool _voiceQuestionAdded = false;
  bool _voiceWelcomed = false;

  bool get _voiceActive => _voice?.isActive ?? false;

  @override
  void initState() {
    super.initState();
    _chatController = AiChatController(widget.repository)
      ..addListener(_onChatChanged);
    _speechRecognitionService =
        widget.speechRecognitionService ?? DeviceSpeechRecognitionService();
    _textToSpeechService =
        widget.textToSpeechService ?? DeviceTextToSpeechService();
    _textToSpeechService.setHandlers(
      onStart: () {
        if (mounted) setState(() {});
      },
      onComplete: () {
        if (mounted && _speakingMessageId != null) {
          setState(() => _speakingMessageId = null);
        }
      },
      onError: (_) {
        if (!mounted) return;
        setState(() => _speakingMessageId = null);
        _showVoiceMessage(
          AppLocalizations.of(context)!.ai_readAloudUnavailable,
        );
      },
    );
    widget.analyticsService?.logEvent('ai_chat_opened');
    widget.extras?.trending.questions().then((questions) {
      if (mounted && questions != null && questions.isNotEmpty) {
        setState(() => _trending = questions);
      }
    });
  }

  @override
  void dispose() {
    _voice
      ?..removeListener(_onVoiceChanged)
      ..dispose();
    _chatController
      ..removeListener(_onChatChanged)
      ..dispose();
    _speechRecognitionService.dispose();
    _textToSpeechService.dispose();
    _textController.dispose();
    _scrollController.dispose();
    _composerFocus.dispose();
    super.dispose();
  }

  void _onChatChanged() {
    if (!mounted) return;
    setState(() {});
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted || !_scrollController.hasClients) return;
      _scrollController.animateTo(
        _scrollController.position.maxScrollExtent,
        duration: const Duration(milliseconds: 250),
        curve: Curves.easeOutCubic,
      );
    });
  }

  Future<void> _send([String? suggestedText]) async {
    final text = (suggestedText ?? _textController.text).trim();
    if (text.isEmpty ||
        text.length > AiChatController.maxInputCharacters ||
        _chatController.isSending ||
        _chatController.chatBlocked) {
      return;
    }

    final requestUsedVoiceInput =
        suggestedText == null && _composerUsedVoiceInput;
    await _stopListening(cancel: false);
    await _stopReadAloud();
    if (!mounted) return;
    _lastRequestUsedVoiceInput = requestUsedVoiceInput;
    _composerUsedVoiceInput = false;
    _textController.clear();
    FocusScope.of(context).unfocus();
    widget.analyticsService?.logEvent('ai_chat_prompt_sent', {
      'turn_count':
          _chatController.messages
              .where((message) => message.role == AiChatRole.user)
              .length +
          1,
      'locale': Localizations.localeOf(context).languageCode,
    });
    await _chatController.sendMessage(
      text: text,
      locale: Localizations.localeOf(context).languageCode,
      streamId: widget.streamId,
    );
    if (!mounted || _chatController.messages.isEmpty) return;
    final last = _chatController.messages.last;
    widget.analyticsService?.logEvent(
      last.isError ? 'ai_chat_error' : 'ai_chat_answer_completed',
      {
        'status': last.status?.name ?? 'error',
        'source_count': last.sources.length,
      },
    );
    if (requestUsedVoiceInput) {
      await _autoReadResponse(last);
    }
  }

  Future<void> _retry() async {
    widget.analyticsService?.logEvent('ai_chat_retry');
    await _chatController.retryLast(
      locale: Localizations.localeOf(context).languageCode,
      streamId: widget.streamId,
    );
    if (!mounted || !_lastRequestUsedVoiceInput) return;
    final messages = _chatController.messages;
    if (messages.isNotEmpty) {
      await _autoReadResponse(messages.last);
    }
  }

  Future<void> _confirmNewChat() async {
    final l = AppLocalizations.of(context)!;
    if (!_chatController.hasMessages) {
      await _startNewChat();
      return;
    }

    final confirmed = await showModalBottomSheet<bool>(
      context: context,
      showDragHandle: true,
      builder: (context) => SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(
            AppSpacing.xl,
            AppSpacing.sm,
            AppSpacing.xl,
            AppSpacing.xl,
          ),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Text(
                l.ai_newChatTitle,
                style: Theme.of(context).textTheme.titleLarge,
              ),
              const SizedBox(height: AppSpacing.sm),
              Text(
                l.ai_newChatMessage,
                style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                  color: Theme.of(context).colorScheme.onSurfaceVariant,
                ),
              ),
              const SizedBox(height: AppSpacing.xl),
              FilledButton(
                onPressed: () => Navigator.pop(context, true),
                child: Text(l.ai_startNew),
              ),
              TextButton(
                onPressed: () => Navigator.pop(context, false),
                child: Text(l.ai_cancel),
              ),
            ],
          ),
        ),
      ),
    );

    if (confirmed == true) await _startNewChat();
  }

  Future<void> _startNewChat() async {
    await _voice?.stop();
    await _stopListening(cancel: true);
    await _stopReadAloud();
    if (!mounted) return;
    _chatController.startNewChat();
    _composerUsedVoiceInput = false;
    _lastRequestUsedVoiceInput = false;
    _textController.clear();
    widget.analyticsService?.logEvent('ai_chat_new_started');
  }

  void _openExplore([AiChatSource? source]) {
    widget.analyticsService?.logEvent('ai_chat_source_opened');
    widget.onOpenExplore(source);
  }

  bool get _isHindiUi => Localizations.localeOf(context).languageCode == 'hi';

  /// Hindi voice for Devanagari answers (or a Hindi UI), otherwise English.
  String _speechLanguageFor(String text) {
    final devanagari = RegExp(r'[\u0900-\u097F]').allMatches(text).length;
    final latin = RegExp(r'[A-Za-z]').allMatches(text).length;
    return devanagari > latin || (_isHindiUi && devanagari > 0)
        ? 'hi-IN'
        : 'en-US';
  }

  // ── Deep dives and feedback ─────────────────────────────────────────────

  Future<void> _openSourceSheet(AiChatSource source) async {
    final extras = widget.extras;
    if (extras == null) return _openExplore(source);
    final hindi = Localizations.localeOf(context).languageCode == 'hi';
    final instituteId = source.instituteId;
    if (instituteId != null) {
      await widget.instituteCatalog?.ensureLoaded();
      if (!mounted) return;
    }
    final hasPage =
        instituteId != null &&
        widget.instituteCatalog?.publicInstituteId(instituteId) != null;
    final dive = extras.deepDive.deepDive(source, hindi: hindi);
    final action = await showModalBottomSheet<int>(
      context: context,
      isScrollControlled: true,
      showDragHandle: true,
      builder: (_) => _SourceSheet(
        source: source,
        deepDive: dive,
        opensInstitute: hasPage,
      ),
    );
    if (action == null || !mounted) return;
    if (action < 0) return _openExplore(source);
    final faqs = (await dive).faqs;
    if (action >= faqs.length) return;
    _chatController.addLocalExchange(
      question: faqs[action].$1,
      answer: faqs[action].$2,
      sources: [source],
      suggestedPrompts: [
        for (var i = 0; i < faqs.length; i++)
          if (i != action) faqs[i].$1,
      ],
    );
  }

  Future<void> _giveFeedback(AiChatMessage message, bool helpful) async {
    final extras = widget.extras;
    if (extras == null) return;
    var reasons = const <String>[];
    var comment = '';
    if (!helpful) {
      final result = await showModalBottomSheet<(List<String>, String)>(
        context: context,
        isScrollControlled: true,
        showDragHandle: true,
        builder: (_) => const _FeedbackSheet(),
      );
      if (result == null || !mounted) return;
      (reasons, comment) = result;
    }
    setState(() => _feedback[message.id] = helpful);
    final messages = _chatController.messages;
    final index = messages.indexWhere((m) => m.id == message.id);
    await extras.feedback.save(
      messageId: message.id,
      helpful: helpful,
      question: index > 0 ? messages[index - 1].content : '',
      answer: message.content,
      reasons: reasons,
      comment: comment,
    );
    if (mounted) {
      _showVoiceMessage(AppLocalizations.of(context)!.ai_feedbackThanks);
    }
  }

  // ── Voice conversation ──────────────────────────────────────────────────

  Future<void> _toggleVoice() async {
    final services = widget.voiceServices;
    if (services == null) return;
    if (_voiceActive) {
      await _voice?.stop();
      widget.analyticsService?.logEvent('ai_chat_voice_ended');
      return;
    }
    final l = AppLocalizations.of(context)!;
    await _stopListening(cancel: true);
    await _stopReadAloud();
    // The speech service owns the microphone permission prompt.
    if (!_isSpeechInitialized) {
      try {
        _isSpeechInitialized = await _speechRecognitionService.initialize(
          onStatus: _onSpeechStatus,
          onError: _onSpeechError,
        );
      } catch (_) {
        _isSpeechInitialized = false;
      }
    }
    if (!mounted) return;
    // Live Voice uses live_audio for PCM capture and Gemini Live for
    // recognition. speech_to_text is used here only as a convenient way to
    // request microphone permission; a device without a speech-recognition
    // provider must not prevent the independent Live Voice path from starting.
    final voice = _voice ??=
        services.createController(streamId: () => widget.streamId)
          ..addListener(_onVoiceChanged)
          ..onQuestion = _onVoiceQuestion
          ..onAnswer = _onVoiceAnswer
          ..onWelcome = _onVoiceWelcome
          ..onUnavailable = _onVoiceUnavailable
          ..onEnded = _onVoiceEnded;
    final settings = services.settings;
    _voiceQuestionAdded = false;
    final welcome = !_voiceWelcomed && !_chatController.hasMessages;
    _voiceWelcomed = true;
    final name = widget.studentName?.trim();
    try {
      await voice.start(
        voiceName: settings.voiceName,
        interruptions: settings.interruptions,
        playAudio: settings.spokenAnswers,
        // Introduces itself once per visit, by name, in a new chat.
        welcomeGreeting: welcome
            ? (name == null || name.isEmpty
                  ? l.ai_voiceWelcome
                  : l.ai_voiceWelcomeNamed(name))
            : null,
        welcomeStarters: [
          l.ai_starterScience,
          l.ai_starterCompare,
          l.ai_starterDesign,
        ],
      );
      widget.analyticsService?.logEvent('ai_chat_voice_started');
    } catch (_) {
      if (mounted) _showVoiceMessage(l.ai_voiceConnectFailed);
    }
  }

  /// Ends voice and opens the message box with the keyboard up.
  Future<void> _typeInstead() async {
    await _voice?.stop();
    widget.analyticsService?.logEvent('ai_chat_voice_ended');
    if (!mounted) return;
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) _composerFocus.requestFocus();
    });
  }

  void _onVoiceQuestion(String question) {
    _voiceQuestionAdded = true;
    _chatController.addVoiceQuestion(question);
  }

  void _onVoiceWelcome(String transcript, List<String> starters) =>
      _chatController.addVoiceAnswer(content: transcript);

  void _onVoiceChanged() {
    if (!mounted) return;
    // A new turn has begun once the heard words are cleared.
    if (_voice?.heardTranscript.isEmpty ?? true) _voiceQuestionAdded = false;
    setState(() {});
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted || !_scrollController.hasClients) return;
      _scrollController.jumpTo(_scrollController.position.maxScrollExtent);
    });
  }

  void _onVoiceAnswer(VoiceAnswer answer) {
    final turn = answer.turn;
    _voiceQuestionAdded = false;
    _chatController.addVoiceAnswer(
      content: answer.spokenText,
      status: turn.noRecordsFound
          ? AiChatStatus.insufficientData
          : AiChatStatus.answered,
      sources: turn.sources.take(3).toList(growable: false),
      suggestedPrompts: turn.suggestions,
      sections: turn.sections,
    );
  }

  void _onVoiceUnavailable() {
    if (!mounted) return;
    _showVoiceMessage(AppLocalizations.of(context)!.ai_voiceNoResponse);
  }

  void _onVoiceEnded(String reason) {
    if (!mounted) return;
    final l = AppLocalizations.of(context)!;
    _showVoiceMessage(
      reason == 'idle' ? l.ai_voiceIdleEnded : l.ai_voiceConnectionLost,
    );
  }

  String _voiceLabel(AppLocalizations l) => switch (_voice?.state) {
    LiveVoiceState.connecting => l.ai_voiceConnecting,
    LiveVoiceState.reconnecting => l.ai_voiceReconnecting,
    LiveVoiceState.thinking => l.ai_voiceThinking,
    LiveVoiceState.speaking => l.ai_voiceAnswering,
    _ => l.ai_voiceLiveListening,
  };

  Future<void> _openVoiceSettings() async {
    final services = widget.voiceServices;
    if (services == null) return;
    await showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      showDragHandle: true,
      builder: (_) => _VoiceSettingsSheet(services: services),
    );
    await services.preview.stop();
    // A running conversation picks up the new settings on restart.
    if (_voiceActive) {
      await _voice?.stop();
      await _toggleVoice();
    }
  }

  void _showVoiceMessage(String message) {
    if (!mounted) return;
    ScaffoldMessenger.of(context)
      ..hideCurrentSnackBar()
      ..showSnackBar(SnackBar(content: Text(message)));
  }

  Future<void> _toggleListening() async {
    if (_chatController.isSending) return;
    if (_isListening) {
      await _stopListening(cancel: false);
      return;
    }

    await _stopReadAloud();
    if (!mounted) return;

    final sessionToken = ++_speechSessionToken;
    _speechInputPrefix = _textController.text.trimRight();
    setState(() {
      _isListening = true;
      _isSpeechInitializing = !_isSpeechInitialized;
    });

    if (!_isSpeechInitialized) {
      try {
        final available = await _speechRecognitionService.initialize(
          onStatus: _onSpeechStatus,
          onError: _onSpeechError,
        );
        if (!mounted || sessionToken != _speechSessionToken || !_isListening) {
          return;
        }
        _isSpeechInitialized = available;
        if (!available) {
          setState(() => _isListening = false);
          _showVoiceMessage(AppLocalizations.of(context)!.ai_voiceUnavailable);
          return;
        }
      } catch (_) {
        if (mounted) {
          setState(() => _isListening = false);
          _showVoiceMessage(AppLocalizations.of(context)!.ai_voiceUnavailable);
        }
        return;
      } finally {
        if (mounted && sessionToken == _speechSessionToken) {
          setState(() => _isSpeechInitializing = false);
        }
      }
    }

    if (!mounted || sessionToken != _speechSessionToken || !_isListening) {
      return;
    }
    try {
      _isSpeechSessionActive = true;
      await _speechRecognitionService.startListening(
        onResult: _onSpeechResult,
        localeId: _isHindiUi ? 'hi_IN' : null,
      );
      if (!mounted || sessionToken != _speechSessionToken || !_isListening) {
        await _speechRecognitionService.cancel();
        return;
      }
      widget.analyticsService?.logEvent('ai_chat_speech_input_started');
    } catch (_) {
      if (mounted) {
        setState(() {
          _isListening = false;
          _isSpeechSessionActive = false;
        });
        _showVoiceMessage(AppLocalizations.of(context)!.ai_voiceError);
      }
    }
  }

  void _onSpeechResult(String recognizedWords, bool _) {
    if (!mounted || !_isListening) return;
    final spokenText = recognizedWords.trim();
    if (spokenText.isNotEmpty) {
      _composerUsedVoiceInput = true;
    }
    final combined = [
      if (_speechInputPrefix.isNotEmpty) _speechInputPrefix,
      if (spokenText.isNotEmpty) spokenText,
    ].join(' ');
    _textController.value = TextEditingValue(
      text: combined,
      selection: TextSelection.collapsed(offset: combined.length),
    );
  }

  Future<void> _autoReadResponse(AiChatMessage message) async {
    if (message.role != AiChatRole.assistant ||
        message.isError ||
        message.content.trim().isEmpty) {
      return;
    }
    await _toggleReadAloud(message);
  }

  void _onSpeechStatus(String status) {
    if (!mounted) return;
    if (status == 'done' ||
        status == 'notListening' ||
        status == 'doneNoResult') {
      setState(() {
        _isListening = false;
        _isSpeechSessionActive = false;
      });
    }
  }

  void _onSpeechError(String _) {
    if (!mounted) return;
    setState(() {
      _isListening = false;
      _isSpeechSessionActive = false;
    });
    _showVoiceMessage(AppLocalizations.of(context)!.ai_voiceError);
  }

  Future<void> _stopListening({required bool cancel}) async {
    if (!_isListening && !_isSpeechInitializing) return;
    _speechSessionToken++;
    final hasActiveSession = _isSpeechSessionActive;
    if (mounted) {
      setState(() {
        _isListening = false;
        _isSpeechInitializing = false;
        _isSpeechSessionActive = false;
      });
    }
    if (!hasActiveSession) return;
    try {
      if (cancel) {
        await _speechRecognitionService.cancel();
      } else {
        await _speechRecognitionService.stop();
      }
    } catch (_) {
      // The text already captured remains available if the platform session
      // ends while a stop request is in flight.
    }
  }

  Future<void> _toggleReadAloud(AiChatMessage message) async {
    if (_speakingMessageId == message.id) {
      await _stopReadAloud();
      return;
    }

    await _stopListening(cancel: true);
    await _stopReadAloud();
    if (!mounted) return;

    setState(() => _speakingMessageId = message.id);
    try {
      final started = await _textToSpeechService.speak(
        message.content,
        language: _speechLanguageFor(message.content),
      );
      if (!mounted) return;
      if (!started) {
        setState(() => _speakingMessageId = null);
        _showVoiceMessage(
          AppLocalizations.of(context)!.ai_readAloudUnavailable,
        );
        return;
      }
      widget.analyticsService?.logEvent('ai_chat_response_read_aloud');
    } catch (_) {
      if (!mounted) return;
      setState(() => _speakingMessageId = null);
      _showVoiceMessage(AppLocalizations.of(context)!.ai_readAloudUnavailable);
    }
  }

  Future<void> _stopReadAloud() async {
    if (_speakingMessageId == null) return;
    try {
      await _textToSpeechService.stop();
    } finally {
      if (mounted && _speakingMessageId != null) {
        setState(() => _speakingMessageId = null);
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context)!;
    final voice = _voice;
    return Column(
      children: [
        _ChatHeader(
          onNewChat: _confirmNewChat,
          onClearChat: _confirmNewChat,
          onVoiceSettings: widget.voiceServices == null
              ? null
              : _openVoiceSettings,
        ),
        Expanded(
          child: _chatController.hasMessages || _liveBubbles.isNotEmpty
              ? _buildConversation(l)
              : _ChatEmptyState(
                  onPromptSelected: _send,
                  trending: _trending,
                  greeting: widget.greeting,
                ),
        ),
        if (_chatController.chatBlocked)
          _BlockedNotice(onOpenExplore: () => _openExplore())
        else
          // The voice panel pops up in place of the composer, so answers
          // and their Explore / college options stay visible above it.
          AnimatedSwitcher(
            duration: const Duration(milliseconds: 250),
            switchInCurve: Curves.easeOutCubic,
            switchOutCurve: Curves.easeInCubic,
            transitionBuilder: (child, animation) => SizeTransition(
              sizeFactor: animation,
              child: FadeTransition(opacity: animation, child: child),
            ),
            child: _voiceActive && voice != null
                ? _VoicePanel(
                    key: const ValueKey('voice'),
                    voice: voice,
                    label: _voiceLabel(l),
                    onClose: _toggleVoice,
                    onType: _typeInstead,
                  )
                : _ChatComposer(
                    key: const ValueKey('composer'),
                    controller: _textController,
                    focusNode: _composerFocus,
                    isSending: _chatController.isSending,
                    isListening: _isListening,
                    onSend: _send,
                    onStop: _chatController.stop,
                    onToggleListening: _toggleListening,
                    onTalk: widget.voiceServices == null ? null : _toggleVoice,
                  ),
          ),
      ],
    );
  }

  /// The voice turn in progress, streamed as chat bubbles: the student's
  /// words until the question is recorded, then the guide's reply.
  List<AiChatMessage> get _liveBubbles {
    final voice = _voice;
    if (!_voiceActive || voice == null) return const [];
    final heard = voice.heardTranscript.trim();
    final spoken = voice.liveTranscript.trim();
    return [
      if (heard.isNotEmpty && !_voiceQuestionAdded)
        AiChatMessage(
          id: 'live-question',
          role: AiChatRole.user,
          content: heard,
          fromVoice: true,
        ),
      if (spoken.isNotEmpty)
        AiChatMessage(
          id: 'live-answer',
          role: AiChatRole.assistant,
          content: spoken,
          fromVoice: true,
        ),
    ];
  }

  /// The guide is preparing a voice answer that hasn't started streaming.
  bool _voiceThinking(List<AiChatMessage> live) =>
      _voice?.state == LiveVoiceState.thinking &&
      live.every((m) => m.role != AiChatRole.assistant);

  Widget _buildConversation(AppLocalizations l) {
    final live = _liveBubbles;
    return ListView.builder(
      controller: _scrollController,
      keyboardDismissBehavior: ScrollViewKeyboardDismissBehavior.onDrag,
      padding: const EdgeInsets.fromLTRB(
        AppSpacing.base,
        AppSpacing.sm,
        AppSpacing.base,
        AppSpacing.xl,
      ),
      itemCount:
          _chatController.messages.length +
          live.length +
          (_chatController.isSending || _voiceThinking(live) ? 1 : 0),
      itemBuilder: (context, index) {
        final liveIndex = index - _chatController.messages.length;
        if (liveIndex >= 0 && liveIndex < live.length) {
          return _MessageBubble(
            message: live[liveIndex],
            isSpeaking: false,
            onToggleReadAloud: () {},
            onOpenExplore: _openExplore,
            onSuggestedPrompt: _send,
          );
        }
        if (liveIndex >= live.length) return const _ThinkingIndicator();
        final message = _chatController.messages[index];
        if (message.isError) {
          return _ChatErrorCard(
            onRetry: _retry,
            onOpenExplore: () => _openExplore(),
          );
        }
        return _MessageBubble(
          message: message,
          isSpeaking: _speakingMessageId == message.id,
          onToggleReadAloud: () => _toggleReadAloud(message),
          onOpenExplore: _openExplore,
          onSuggestedPrompt: _send,
          onSourceTap: widget.extras == null ? null : _openSourceSheet,
          feedback: _feedback[message.id],
          onFeedback: widget.extras == null || message.isError
              ? null
              : (helpful) => _giveFeedback(message, helpful),
        );
      },
    );
  }
}

class _ChatHeader extends StatelessWidget {
  final VoidCallback onNewChat;
  final VoidCallback onClearChat;
  final VoidCallback? onVoiceSettings;

  const _ChatHeader({
    required this.onNewChat,
    required this.onClearChat,
    this.onVoiceSettings,
  });

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context)!;
    final colorScheme = Theme.of(context).colorScheme;
    return Container(
      padding: const EdgeInsets.fromLTRB(
        AppSpacing.base,
        AppSpacing.sm,
        AppSpacing.sm,
        AppSpacing.sm,
      ),
      decoration: BoxDecoration(
        color: colorScheme.surface,
        border: Border(bottom: BorderSide(color: colorScheme.outlineVariant)),
      ),
      child: Row(
        children: [
          Container(
            width: 40,
            height: 40,
            decoration: BoxDecoration(
              gradient: AppColors.primaryGradient,
              borderRadius: AppRadius.mdAll,
            ),
            child: const Icon(
              Icons.auto_awesome_rounded,
              color: Colors.white,
              semanticLabel: 'CareerPath AI',
            ),
          ),
          const SizedBox(width: AppSpacing.md),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  l.ai_title,
                  style: Theme.of(context).textTheme.titleMedium?.copyWith(
                    fontWeight: FontWeight.w700,
                  ),
                ),
                Text(
                  l.ai_subtitle,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: Theme.of(context).textTheme.bodySmall?.copyWith(
                    color: colorScheme.onSurfaceVariant,
                  ),
                ),
              ],
            ),
          ),
          IconButton(
            onPressed: onNewChat,
            tooltip: l.ai_newChat,
            icon: const Icon(Icons.add_comment_outlined),
          ),
          PopupMenuButton<String>(
            tooltip: l.ai_clearChat,
            onSelected: (value) =>
                value == 'voice' ? onVoiceSettings?.call() : onClearChat(),
            itemBuilder: (context) => [
              if (onVoiceSettings != null)
                PopupMenuItem(
                  value: 'voice',
                  child: Row(
                    children: [
                      const Icon(Icons.record_voice_over_outlined),
                      const SizedBox(width: AppSpacing.md),
                      Text(l.ai_voiceSettings),
                    ],
                  ),
                ),
              PopupMenuItem(
                value: 'clear',
                child: Row(
                  children: [
                    const Icon(Icons.delete_outline_rounded),
                    const SizedBox(width: AppSpacing.md),
                    Text(l.ai_clearChat),
                  ],
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }
}

class _ChatEmptyState extends StatelessWidget {
  final ValueChanged<String> onPromptSelected;
  final List<String>? trending;
  final String? greeting;

  const _ChatEmptyState({
    required this.onPromptSelected,
    this.trending,
    this.greeting,
  });

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context)!;
    final colorScheme = Theme.of(context).colorScheme;
    final prompts =
        trending ??
        [l.ai_starterScience, l.ai_starterCompare, l.ai_starterDesign];

    return SingleChildScrollView(
      padding: const EdgeInsets.all(AppSpacing.xl),
      child: Column(
        children: [
          const SizedBox(height: AppSpacing.lg),
          Container(
            width: 76,
            height: 76,
            decoration: BoxDecoration(
              gradient: AppColors.primaryGradient,
              shape: BoxShape.circle,
              boxShadow: AppShadows.medium(colorScheme.primary),
            ),
            child: const Icon(
              Icons.auto_awesome_rounded,
              size: 36,
              color: Colors.white,
            ),
          ),
          const SizedBox(height: AppSpacing.lg),
          // The student's greeting when known; the header above already
          // says what to ask about.
          Text(
            greeting ?? l.ai_subtitle,
            textAlign: TextAlign.center,
            style: Theme.of(
              context,
            ).textTheme.headlineSmall?.copyWith(fontWeight: FontWeight.w700),
          ),
          const SizedBox(height: AppSpacing.sm),
          Text(
            l.ai_scopeNotice,
            textAlign: TextAlign.center,
            style: Theme.of(context).textTheme.bodyMedium?.copyWith(
              color: colorScheme.onSurfaceVariant,
              height: 1.5,
            ),
          ),
          const SizedBox(height: AppSpacing.xl),
          if (trending != null)
            Padding(
              padding: const EdgeInsets.only(bottom: AppSpacing.sm),
              child: Align(
                alignment: Alignment.centerLeft,
                child: Text(
                  l.ai_trendingTitle,
                  style: Theme.of(
                    context,
                  ).textTheme.titleSmall?.copyWith(fontWeight: FontWeight.w700),
                ),
              ),
            ),
          ...prompts.map(
            (prompt) => Padding(
              padding: const EdgeInsets.only(bottom: AppSpacing.sm),
              child: SizedBox(
                width: double.infinity,
                child: OutlinedButton.icon(
                  onPressed: () => onPromptSelected(prompt),
                  icon: const Icon(Icons.chat_bubble_outline_rounded, size: 20),
                  label: Align(
                    alignment: Alignment.centerLeft,
                    child: Text(prompt),
                  ),
                  style: OutlinedButton.styleFrom(
                    padding: const EdgeInsets.symmetric(
                      horizontal: AppSpacing.base,
                      vertical: AppSpacing.md,
                    ),
                  ),
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _MessageBubble extends StatelessWidget {
  final AiChatMessage message;
  final bool isSpeaking;
  final VoidCallback onToggleReadAloud;
  final ValueChanged<AiChatSource?> onOpenExplore;
  final ValueChanged<String> onSuggestedPrompt;
  final ValueChanged<AiChatSource>? onSourceTap;
  final bool? feedback;
  final ValueChanged<bool>? onFeedback;

  const _MessageBubble({
    required this.message,
    required this.isSpeaking,
    required this.onToggleReadAloud,
    required this.onOpenExplore,
    required this.onSuggestedPrompt,
    this.onSourceTap,
    this.feedback,
    this.onFeedback,
  });

  @override
  Widget build(BuildContext context) {
    final isUser = message.role == AiChatRole.user;
    final l = AppLocalizations.of(context)!;
    final colorScheme = Theme.of(context).colorScheme;
    final isWarning = message.status == AiChatStatus.policyWarning;
    final isInsufficient = message.status == AiChatStatus.insufficientData;

    return Semantics(
      label: isUser
          ? 'You: ${message.content}'
          : 'AI Guide: ${message.content}',
      child: Align(
        alignment: isUser ? Alignment.centerRight : Alignment.centerLeft,
        child: Container(
          constraints: BoxConstraints(
            maxWidth: MediaQuery.sizeOf(context).width * 0.84,
          ),
          margin: const EdgeInsets.only(bottom: AppSpacing.md),
          padding: const EdgeInsets.all(AppSpacing.md),
          decoration: BoxDecoration(
            color: isUser
                ? colorScheme.primary
                : isWarning
                ? AppColors.warning.withValues(alpha: 0.12)
                : colorScheme.surface,
            borderRadius: BorderRadius.only(
              topLeft: const Radius.circular(AppRadius.lg),
              topRight: const Radius.circular(AppRadius.lg),
              bottomLeft: Radius.circular(isUser ? AppRadius.lg : AppRadius.sm),
              bottomRight: Radius.circular(
                isUser ? AppRadius.sm : AppRadius.lg,
              ),
            ),
            border: isUser
                ? null
                : Border.all(
                    color: isWarning
                        ? AppColors.warning.withValues(alpha: 0.5)
                        : colorScheme.outlineVariant,
                  ),
            boxShadow: isUser ? null : AppShadows.soft(colorScheme.shadow),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              if (!isUser && message.sections.isNotEmpty)
                _AnswerSections(sections: message.sections)
              else
                Text(
                  message.content,
                  style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                    color: isUser ? colorScheme.onPrimary : null,
                    height: 1.45,
                  ),
                ),
              if (!isUser && message.sources.isNotEmpty) ...[
                const SizedBox(height: AppSpacing.md),
                Text(
                  l.ai_sources,
                  style: Theme.of(context).textTheme.labelMedium?.copyWith(
                    fontWeight: FontWeight.w700,
                    color: colorScheme.onSurfaceVariant,
                  ),
                ),
                const SizedBox(height: AppSpacing.xs),
                Wrap(
                  spacing: AppSpacing.sm,
                  runSpacing: AppSpacing.xs,
                  children: message.sources
                      .map(
                        (source) => ActionChip(
                          avatar: const Icon(Icons.explore_outlined, size: 17),
                          label: Text(source.title),
                          onPressed: () => onSourceTap != null
                              ? onSourceTap!(source)
                              : onOpenExplore(source),
                        ),
                      )
                      .toList(growable: false),
                ),
              ],
              if (!isUser) ...[
                const SizedBox(height: AppSpacing.xs),
                Align(
                  alignment: Alignment.centerRight,
                  child: Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      if (onFeedback != null) ...[
                        IconButton(
                          visualDensity: VisualDensity.compact,
                          tooltip: l.ai_feedbackHelpful,
                          onPressed: () => onFeedback!(true),
                          icon: Icon(
                            feedback == true
                                ? Icons.thumb_up_rounded
                                : Icons.thumb_up_outlined,
                            size: 18,
                          ),
                        ),
                        IconButton(
                          visualDensity: VisualDensity.compact,
                          tooltip: l.ai_feedbackNotHelpful,
                          onPressed: () => onFeedback!(false),
                          icon: Icon(
                            feedback == false
                                ? Icons.thumb_down_rounded
                                : Icons.thumb_down_outlined,
                            size: 18,
                          ),
                        ),
                      ],
                      IconButton(
                        visualDensity: VisualDensity.compact,
                        tooltip: isSpeaking ? l.ai_stopReading : l.ai_readAloud,
                        onPressed: onToggleReadAloud,
                        icon: Icon(
                          isSpeaking
                              ? Icons.stop_circle_outlined
                              : Icons.volume_up_rounded,
                          size: 20,
                        ),
                      ),
                      IconButton(
                        visualDensity: VisualDensity.compact,
                        tooltip: l.ai_copy,
                        onPressed: () async {
                          await Clipboard.setData(
                            ClipboardData(text: message.content),
                          );
                          if (context.mounted) {
                            ScaffoldMessenger.of(context).showSnackBar(
                              SnackBar(content: Text(l.ai_copied)),
                            );
                          }
                        },
                        icon: const Icon(Icons.copy_rounded, size: 18),
                      ),
                    ],
                  ),
                ),
              ],
              if (isInsufficient) ...[
                const SizedBox(height: AppSpacing.xs),
                SizedBox(
                  width: double.infinity,
                  child: FilledButton.tonalIcon(
                    onPressed: () => onOpenExplore(null),
                    icon: const Icon(Icons.explore_rounded),
                    label: Text(l.ai_openExplore),
                  ),
                ),
              ],
              if (!isUser && message.suggestedPrompts.isNotEmpty) ...[
                const SizedBox(height: AppSpacing.sm),
                Wrap(
                  spacing: AppSpacing.sm,
                  runSpacing: AppSpacing.sm,
                  children: message.suggestedPrompts
                      .take(3)
                      .map(
                        (prompt) => ActionChip(
                          label: Text(prompt),
                          onPressed: () => onSuggestedPrompt(prompt),
                        ),
                      )
                      .toList(growable: false),
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }
}

class _ThinkingIndicator extends StatelessWidget {
  const _ThinkingIndicator();

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context)!;
    final colorScheme = Theme.of(context).colorScheme;
    return Align(
      alignment: Alignment.centerLeft,
      child: Container(
        margin: const EdgeInsets.only(bottom: AppSpacing.md),
        padding: const EdgeInsets.symmetric(
          horizontal: AppSpacing.base,
          vertical: AppSpacing.md,
        ),
        decoration: BoxDecoration(
          color: colorScheme.surface,
          borderRadius: AppRadius.lgAll,
          border: Border.all(color: colorScheme.outlineVariant),
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            SizedBox(
              width: 18,
              height: 18,
              child: CircularProgressIndicator(
                strokeWidth: 2,
                color: colorScheme.primary,
              ),
            ),
            const SizedBox(width: AppSpacing.sm),
            Text(l.ai_checkingData),
          ],
        ),
      ),
    );
  }
}

class _ChatErrorCard extends StatelessWidget {
  final VoidCallback onRetry;
  final VoidCallback onOpenExplore;

  const _ChatErrorCard({required this.onRetry, required this.onOpenExplore});

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context)!;
    final colorScheme = Theme.of(context).colorScheme;
    return Card(
      color: colorScheme.errorContainer,
      child: Padding(
        padding: const EdgeInsets.all(AppSpacing.base),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Icon(Icons.error_outline_rounded, color: colorScheme.error),
                const SizedBox(width: AppSpacing.sm),
                Expanded(child: Text(l.ai_errorMessage)),
              ],
            ),
            const SizedBox(height: AppSpacing.md),
            Wrap(
              spacing: AppSpacing.sm,
              children: [
                FilledButton.tonal(
                  onPressed: onRetry,
                  style: FilledButton.styleFrom(minimumSize: const Size(0, 48)),
                  child: Text(l.ai_retry),
                ),
                TextButton(
                  onPressed: onOpenExplore,
                  style: TextButton.styleFrom(minimumSize: const Size(0, 48)),
                  child: Text(l.ai_openExplore),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

class _BlockedNotice extends StatelessWidget {
  final VoidCallback onOpenExplore;

  const _BlockedNotice({required this.onOpenExplore});

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context)!;
    final colorScheme = Theme.of(context).colorScheme;
    return SafeArea(
      top: false,
      child: Container(
        width: double.infinity,
        margin: const EdgeInsets.all(AppSpacing.base),
        padding: const EdgeInsets.all(AppSpacing.base),
        decoration: BoxDecoration(
          color: colorScheme.errorContainer,
          borderRadius: AppRadius.lgAll,
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              l.ai_blockedTitle,
              style: Theme.of(context).textTheme.titleSmall?.copyWith(
                color: colorScheme.onErrorContainer,
                fontWeight: FontWeight.w700,
              ),
            ),
            const SizedBox(height: AppSpacing.xs),
            Text(
              l.ai_blockedMessage,
              style: TextStyle(color: colorScheme.onErrorContainer),
            ),
            const SizedBox(height: AppSpacing.sm),
            TextButton.icon(
              onPressed: onOpenExplore,
              icon: const Icon(Icons.explore_rounded),
              label: Text(l.ai_openExplore),
            ),
          ],
        ),
      ),
    );
  }
}

class _ChatComposer extends StatefulWidget {
  final TextEditingController controller;
  final FocusNode? focusNode;
  final bool isSending;
  final bool isListening;
  final VoidCallback onSend;
  final VoidCallback onStop;
  final VoidCallback onToggleListening;

  const _ChatComposer({
    super.key,
    required this.controller,
    this.focusNode,
    required this.isSending,
    required this.isListening,
    required this.onSend,
    required this.onStop,
    required this.onToggleListening,
    this.onTalk,
  });

  final VoidCallback? onTalk;

  @override
  State<_ChatComposer> createState() => _ChatComposerState();
}

class _ChatComposerState extends State<_ChatComposer> {
  @override
  void initState() {
    super.initState();
    widget.controller.addListener(_onTextChanged);
  }

  @override
  void didUpdateWidget(covariant _ChatComposer oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.controller != widget.controller) {
      oldWidget.controller.removeListener(_onTextChanged);
      widget.controller.addListener(_onTextChanged);
    }
  }

  @override
  void dispose() {
    widget.controller.removeListener(_onTextChanged);
    super.dispose();
  }

  void _onTextChanged() => setState(() {});

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context)!;
    final colorScheme = Theme.of(context).colorScheme;
    final length = widget.controller.text.characters.length;
    final isTooLong = length > AiChatController.maxInputCharacters;
    final canSend = length > 0 && !isTooLong && !widget.isSending;

    return SafeArea(
      top: false,
      child: Container(
        padding: const EdgeInsets.fromLTRB(
          AppSpacing.base,
          AppSpacing.sm,
          AppSpacing.base,
          AppSpacing.md,
        ),
        decoration: BoxDecoration(
          color: colorScheme.surface,
          border: Border(top: BorderSide(color: colorScheme.outlineVariant)),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.end,
          children: [
            Row(
              crossAxisAlignment: CrossAxisAlignment.end,
              children: [
                Expanded(
                  child: TextField(
                    controller: widget.controller,
                    focusNode: widget.focusNode,
                    minLines: 1,
                    maxLines: 4,
                    maxLength: AiChatController.maxInputCharacters + 1,
                    buildCounter:
                        (
                          context, {
                          required currentLength,
                          required isFocused,
                          maxLength,
                        }) => null,
                    textCapitalization: TextCapitalization.sentences,
                    textInputAction: TextInputAction.newline,
                    decoration: InputDecoration(
                      hintText: widget.isListening
                          ? l.ai_voiceListening
                          : l.ai_inputHint,
                      errorText: isTooLong
                          ? l.ai_messageTooLong(
                              AiChatController.maxInputCharacters,
                            )
                          : null,
                      suffixIcon: IconButton(
                        tooltip: widget.isListening
                            ? l.ai_voiceInputStop
                            : l.ai_voiceInputStart,
                        onPressed: widget.isSending
                            ? null
                            : widget.onToggleListening,
                        style: widget.isListening
                            ? IconButton.styleFrom(
                                backgroundColor: colorScheme.errorContainer,
                                foregroundColor: colorScheme.error,
                              )
                            : null,
                        icon: Icon(
                          widget.isListening
                              ? Icons.mic_rounded
                              : Icons.mic_none_rounded,
                        ),
                      ),
                    ),
                  ),
                ),
                if (widget.onTalk != null && !widget.isSending) ...[
                  const SizedBox(width: AppSpacing.sm),
                  SizedBox(
                    width: 48,
                    height: 48,
                    child: IconButton.filledTonal(
                      tooltip: l.ai_voiceTalkTooltip,
                      onPressed: widget.onTalk,
                      icon: const Icon(Icons.graphic_eq_rounded),
                    ),
                  ),
                ],
                const SizedBox(width: AppSpacing.sm),
                SizedBox(
                  width: 48,
                  height: 48,
                  child: IconButton.filled(
                    tooltip: widget.isSending ? l.ai_stop : l.ai_inputHint,
                    onPressed: widget.isSending
                        ? widget.onStop
                        : canSend
                        ? widget.onSend
                        : null,
                    icon: Icon(
                      widget.isSending
                          ? Icons.stop_rounded
                          : Icons.arrow_upward_rounded,
                    ),
                  ),
                ),
              ],
            ),
            if (length >= 450)
              Padding(
                padding: const EdgeInsets.only(top: AppSpacing.xs),
                child: Text(
                  '$length/${AiChatController.maxInputCharacters}',
                  style: Theme.of(context).textTheme.labelSmall?.copyWith(
                    color: isTooLong
                        ? colorScheme.error
                        : colorScheme.onSurfaceVariant,
                  ),
                ),
              ),
          ],
        ),
      ),
    );
  }
}

/// Replaces the composer while a voice conversation runs, at the same
/// size: keyboard button, a pill with the rotating orb and status, and the
/// end button where Send was. The pill covers the Talk button's spot so a
/// double tap on Talk doesn't end voice. Replies stream into the chat above.
class _VoicePanel extends StatelessWidget {
  final LiveVoiceController voice;
  final String label;
  final VoidCallback onClose;
  final VoidCallback onType;

  const _VoicePanel({
    super.key,
    required this.voice,
    required this.label,
    required this.onClose,
    required this.onType,
  });

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context)!;
    final theme = Theme.of(context);
    final colorScheme = theme.colorScheme;
    final input = theme.inputDecorationTheme;
    return SafeArea(
      top: false,
      child: Container(
        padding: const EdgeInsets.fromLTRB(
          AppSpacing.base,
          AppSpacing.sm,
          AppSpacing.base,
          AppSpacing.md,
        ),
        decoration: BoxDecoration(
          color: colorScheme.surface,
          border: Border(top: BorderSide(color: colorScheme.outlineVariant)),
        ),
        child: Row(
          children: [
            SizedBox(
              width: 48,
              height: 48,
              child: IconButton.filledTonal(
                tooltip: l.ai_voiceTypeInstead,
                onPressed: onType,
                icon: const Icon(Icons.keyboard_alt_outlined),
              ),
            ),
            const SizedBox(width: AppSpacing.sm),
            Expanded(
              child: Container(
                height: 56,
                padding: const EdgeInsets.symmetric(horizontal: AppSpacing.sm),
                decoration: BoxDecoration(
                  color: input.fillColor ?? colorScheme.surfaceContainerHighest,
                  borderRadius: BorderRadius.circular(AppRadius.md),
                  border: Border.all(color: colorScheme.outlineVariant),
                ),
                child: Row(
                  children: [
                    _VoiceOrb(state: voice.state, level: voice.inputLevel),
                    const SizedBox(width: AppSpacing.sm),
                    Expanded(
                      child: Semantics(
                        liveRegion: true,
                        child: Text(
                          label,
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: theme.textTheme.bodyLarge?.copyWith(
                            color: colorScheme.onSurfaceVariant,
                            fontWeight: FontWeight.w500,
                          ),
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ),
            const SizedBox(width: AppSpacing.sm),
            SizedBox(
              width: 48,
              height: 48,
              child: IconButton.filled(
                tooltip: l.ai_voiceEnd,
                onPressed: onClose,
                icon: const Icon(Icons.close_rounded),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

/// Rotating orb: always turns, swells with the microphone while listening,
/// ripples while the guide speaks and shows a ring while it thinks or
/// connects.
class _VoiceOrb extends StatefulWidget {
  final LiveVoiceState state;
  final ValueListenable<double> level;

  const _VoiceOrb({required this.state, required this.level});

  @override
  State<_VoiceOrb> createState() => _VoiceOrbState();
}

class _VoiceOrbState extends State<_VoiceOrb>
    with SingleTickerProviderStateMixin {
  static const _size = 30.0;

  late final AnimationController _clock = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 3000),
  );

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (MediaQuery.disableAnimationsOf(context)) {
      _clock.stop();
    } else if (!_clock.isAnimating) {
      _clock.repeat();
    }
  }

  @override
  void dispose() {
    _clock.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final colorScheme = Theme.of(context).colorScheme;
    final primary = colorScheme.primary;
    final state = widget.state;
    final busy =
        state == LiveVoiceState.connecting ||
        state == LiveVoiceState.reconnecting ||
        state == LiveVoiceState.thinking;
    return SizedBox.square(
      dimension: _size * 1.5,
      child: AnimatedBuilder(
        animation: Listenable.merge([_clock, widget.level]),
        builder: (context, _) {
          final t = _clock.value;
          final level = widget.level.value;
          final scale = switch (state) {
            LiveVoiceState.listening => 1 + 0.18 * level,
            LiveVoiceState.speaking => 1 + 0.05 * math.sin(t * 8 * math.pi),
            LiveVoiceState.thinking => 0.94,
            _ => 0.9,
          };
          return Stack(
            alignment: Alignment.center,
            children: [
              if (state == LiveVoiceState.speaking)
                for (var i = 0; i < 2; i++) _ring(primary, (t * 2 + i / 2) % 1),
              if (busy)
                SizedBox.square(
                  dimension: _size * 1.2,
                  child: CircularProgressIndicator(
                    strokeWidth: 2.5,
                    color: primary.withValues(alpha: 0.6),
                  ),
                ),
              Transform.scale(
                scale: scale,
                child: Transform.rotate(
                  angle: t * 2 * math.pi,
                  child: Container(
                    width: _size,
                    height: _size,
                    decoration: BoxDecoration(
                      shape: BoxShape.circle,
                      gradient: const SweepGradient(
                        colors: [
                          Color(0xFF4F46E5),
                          Color(0xFF7C3AED),
                          Color(0xFF06B6D4),
                          Color(0xFF4F46E5),
                        ],
                      ),
                      boxShadow: [
                        BoxShadow(
                          color: primary.withValues(alpha: 0.35),
                          blurRadius: 8,
                        ),
                      ],
                    ),
                    child: DecoratedBox(
                      decoration: BoxDecoration(
                        shape: BoxShape.circle,
                        gradient: RadialGradient(
                          center: const Alignment(-0.3, -0.35),
                          radius: 0.85,
                          colors: [
                            Colors.white.withValues(alpha: 0.45),
                            Colors.white.withValues(alpha: 0),
                          ],
                        ),
                      ),
                    ),
                  ),
                ),
              ),
            ],
          );
        },
      ),
    );
  }

  /// One expanding, fading ripple at [phase] (0 → 1).
  Widget _ring(Color color, double phase) => Container(
    width: _size * (1 + 0.55 * phase),
    height: _size * (1 + 0.55 * phase),
    decoration: BoxDecoration(
      shape: BoxShape.circle,
      border: Border.all(
        color: color.withValues(alpha: 0.45 * (1 - phase)),
        width: 2,
      ),
    ),
  );
}

/// Voice preferences: interruptions, spoken answers and the guide's voice.
class _VoiceSettingsSheet extends StatefulWidget {
  final AiVoiceServices services;

  const _VoiceSettingsSheet({required this.services});

  @override
  State<_VoiceSettingsSheet> createState() => _VoiceSettingsSheetState();
}

class _VoiceSettingsSheetState extends State<_VoiceSettingsSheet> {
  String? _previewing;

  Future<void> _preview(String voice) async {
    setState(() => _previewing = voice);
    try {
      await widget.services.preview.play(voice);
    } catch (_) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(
              AppLocalizations.of(context)!.ai_voicePreviewUnavailable,
            ),
          ),
        );
      }
    } finally {
      if (mounted && _previewing == voice) setState(() => _previewing = null);
    }
  }

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context)!;
    final settings = widget.services.settings;
    final colorScheme = Theme.of(context).colorScheme;
    return SafeArea(
      child: SizedBox(
        height: MediaQuery.sizeOf(context).height * .8,
        child: ListView(
          padding: const EdgeInsets.fromLTRB(
            AppSpacing.xl,
            0,
            AppSpacing.xl,
            AppSpacing.xl,
          ),
          children: [
            Text(
              l.ai_voiceSettings,
              style: Theme.of(context).textTheme.titleLarge,
            ),
            SwitchListTile(
              contentPadding: EdgeInsets.zero,
              title: Text(l.ai_voiceInterruptions),
              subtitle: Text(l.ai_voiceInterruptionsHint),
              value: settings.interruptions,
              onChanged: (value) async {
                await settings.setInterruptions(value);
                setState(() {});
              },
            ),
            SwitchListTile(
              contentPadding: EdgeInsets.zero,
              title: Text(l.ai_voiceSpokenAnswers),
              subtitle: Text(l.ai_voiceSpokenAnswersHint),
              value: settings.spokenAnswers,
              onChanged: (value) async {
                await settings.setSpokenAnswers(value);
                setState(() {});
              },
            ),
            const SizedBox(height: AppSpacing.sm),
            Text(
              l.ai_voiceChoose,
              style: Theme.of(
                context,
              ).textTheme.titleSmall?.copyWith(fontWeight: FontWeight.w700),
            ),
            for (final (name, style) in AiProviderConfig.voices)
              ListTile(
                contentPadding: EdgeInsets.zero,
                leading: Icon(
                  settings.voiceName == name
                      ? Icons.radio_button_checked_rounded
                      : Icons.radio_button_off_rounded,
                  color: colorScheme.primary,
                ),
                title: Text(name),
                subtitle: Text(style),
                onTap: () async {
                  await settings.setVoiceName(name);
                  setState(() {});
                },
                trailing: IconButton(
                  tooltip: l.ai_voicePreview,
                  onPressed: _previewing == null ? () => _preview(name) : null,
                  icon: _previewing == name
                      ? const SizedBox.square(
                          dimension: 20,
                          child: CircularProgressIndicator(strokeWidth: 2),
                        )
                      : const Icon(Icons.play_circle_outline_rounded),
                ),
              ),
          ],
        ),
      ),
    );
  }
}

/// Structured answer: each section as a bold heading and its text.
class _AnswerSections extends StatelessWidget {
  final List<AiAnswerSection> sections;

  const _AnswerSections({required this.sections});

  @override
  Widget build(BuildContext context) {
    final textTheme = Theme.of(context).textTheme;
    final colorScheme = Theme.of(context).colorScheme;
    final generic =
        sections.length == 1 &&
        const {
          'summary',
          'answer',
        }.contains(sections.first.title.toLowerCase());
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        for (var i = 0; i < sections.length; i++) ...[
          if (i > 0) const SizedBox(height: AppSpacing.md),
          if (!generic)
            Padding(
              padding: const EdgeInsets.only(bottom: AppSpacing.xs),
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Padding(
                    padding: const EdgeInsets.only(top: 2),
                    child: Icon(
                      Icons.auto_awesome_rounded,
                      size: 15,
                      color: colorScheme.primary,
                    ),
                  ),
                  const SizedBox(width: AppSpacing.xs),
                  Expanded(
                    child: Text(
                      sections[i].title,
                      style: textTheme.titleSmall?.copyWith(
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                  ),
                ],
              ),
            ),
          Text(
            sections[i].body,
            style: textTheme.bodyMedium?.copyWith(height: 1.45),
          ),
        ],
      ],
    );
  }
}

/// "Learn more about this": a short intro, questions with instant answers
/// and a link to its page. Pops the tapped question index, or -1 for the link.
class _SourceSheet extends StatelessWidget {
  final AiChatSource source;
  final Future<AiDeepDive> deepDive;

  /// Whether the link opens an institute page instead of Explore.
  final bool opensInstitute;

  const _SourceSheet({
    required this.source,
    required this.deepDive,
    required this.opensInstitute,
  });

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context)!;
    return SafeArea(
      child: ConstrainedBox(
        constraints: BoxConstraints(
          maxHeight: MediaQuery.sizeOf(context).height * 0.8,
        ),
        child: FutureBuilder<AiDeepDive>(
          future: deepDive,
          builder: (context, snapshot) {
            final dive = snapshot.data;
            return ListView(
              shrinkWrap: true,
              padding: const EdgeInsets.fromLTRB(
                AppSpacing.xl,
                0,
                AppSpacing.xl,
                AppSpacing.xl,
              ),
              children: [
                Text(
                  l.ai_learnMore.toUpperCase(),
                  style: Theme.of(context).textTheme.labelSmall?.copyWith(
                    color: Theme.of(context).colorScheme.primary,
                    fontWeight: FontWeight.w700,
                  ),
                ),
                const SizedBox(height: AppSpacing.xs),
                Text(
                  source.title,
                  style: Theme.of(
                    context,
                  ).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w700),
                ),
                const SizedBox(height: AppSpacing.md),
                if (dive == null)
                  const Padding(
                    padding: EdgeInsets.symmetric(vertical: AppSpacing.xl),
                    child: Center(child: CircularProgressIndicator()),
                  )
                else ...[
                  Text(
                    dive.intro,
                    style: Theme.of(
                      context,
                    ).textTheme.bodyLarge?.copyWith(height: 1.5),
                  ),
                  const SizedBox(height: AppSpacing.md),
                  for (var i = 0; i < dive.faqs.length; i++)
                    Padding(
                      padding: const EdgeInsets.only(bottom: AppSpacing.sm),
                      child: OutlinedButton.icon(
                        onPressed: () => Navigator.pop(context, i),
                        icon: const Icon(
                          Icons.chat_bubble_outline_rounded,
                          size: 18,
                        ),
                        label: Align(
                          alignment: Alignment.centerLeft,
                          child: Text(dive.faqs[i].$1),
                        ),
                      ),
                    ),
                  const SizedBox(height: AppSpacing.xs),
                  FilledButton.tonalIcon(
                    onPressed: () => Navigator.pop(context, -1),
                    icon: Icon(
                      opensInstitute
                          ? Icons.school_rounded
                          : Icons.explore_rounded,
                    ),
                    label: Text(
                      opensInstitute ? l.ai_openInstitute : l.ai_openInExplore,
                    ),
                  ),
                ],
              ],
            );
          },
        ),
      ),
    );
  }
}

/// "Not helpful" reasons and an optional comment; pops (reasons, comment).
class _FeedbackSheet extends StatefulWidget {
  const _FeedbackSheet();

  @override
  State<_FeedbackSheet> createState() => _FeedbackSheetState();
}

class _FeedbackSheetState extends State<_FeedbackSheet> {
  final _selected = <String>{};
  final _comment = TextEditingController();

  @override
  void dispose() {
    _comment.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context)!;
    final reasons = [
      l.ai_feedbackReasonWrong,
      l.ai_feedbackReasonIrrelevant,
      l.ai_feedbackReasonMissing,
      l.ai_feedbackReasonUnclear,
    ];
    return Padding(
      padding: EdgeInsets.fromLTRB(
        AppSpacing.xl,
        0,
        AppSpacing.xl,
        AppSpacing.xl + MediaQuery.viewInsetsOf(context).bottom,
      ),
      child: SafeArea(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(
              l.ai_feedbackTitle,
              style: Theme.of(context).textTheme.titleLarge,
            ),
            const SizedBox(height: AppSpacing.md),
            Wrap(
              spacing: AppSpacing.sm,
              runSpacing: AppSpacing.sm,
              children: [
                for (final reason in reasons)
                  FilterChip(
                    label: Text(reason),
                    selected: _selected.contains(reason),
                    onSelected: (on) => setState(
                      () =>
                          on ? _selected.add(reason) : _selected.remove(reason),
                    ),
                  ),
              ],
            ),
            const SizedBox(height: AppSpacing.md),
            TextField(
              controller: _comment,
              maxLines: 3,
              decoration: InputDecoration(
                hintText: l.ai_feedbackCommentHint,
                border: const OutlineInputBorder(),
              ),
            ),
            const SizedBox(height: AppSpacing.md),
            FilledButton(
              onPressed: () => Navigator.pop(context, (
                _selected.toList(),
                _comment.text.trim(),
              )),
              child: Text(l.ai_feedbackSubmit),
            ),
          ],
        ),
      ),
    );
  }
}
