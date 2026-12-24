import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:intl/intl.dart' as intl;

import 'app_localizations_bn.dart';
import 'app_localizations_en.dart';
import 'app_localizations_gu.dart';
import 'app_localizations_hi.dart';
import 'app_localizations_kn.dart';
import 'app_localizations_ml.dart';
import 'app_localizations_mr.dart';
import 'app_localizations_or.dart';
import 'app_localizations_pa.dart';
import 'app_localizations_ta.dart';
import 'app_localizations_te.dart';

// ignore_for_file: type=lint

/// Callers can lookup localized strings with an instance of AppLocalizations
/// returned by `AppLocalizations.of(context)`.
///
/// Applications need to include `AppLocalizations.delegate()` in their app's
/// `localizationDelegates` list, and the locales they support in the app's
/// `supportedLocales` list. For example:
///
/// ```dart
/// import 'l10n/app_localizations.dart';
///
/// return MaterialApp(
///   localizationsDelegates: AppLocalizations.localizationsDelegates,
///   supportedLocales: AppLocalizations.supportedLocales,
///   home: MyApplicationHome(),
/// );
/// ```
///
/// ## Update pubspec.yaml
///
/// Please make sure to update your pubspec.yaml to include the following
/// packages:
///
/// ```yaml
/// dependencies:
///   # Internationalization support.
///   flutter_localizations:
///     sdk: flutter
///   intl: any # Use the pinned version from flutter_localizations
///
///   # Rest of dependencies
/// ```
///
/// ## iOS Applications
///
/// iOS applications define key application metadata, including supported
/// locales, in an Info.plist file that is built into the application bundle.
/// To configure the locales supported by your app, you’ll need to edit this
/// file.
///
/// First, open your project’s ios/Runner.xcworkspace Xcode workspace file.
/// Then, in the Project Navigator, open the Info.plist file under the Runner
/// project’s Runner folder.
///
/// Next, select the Information Property List item, select Add Item from the
/// Editor menu, then select Localizations from the pop-up menu.
///
/// Select and expand the newly-created Localizations item then, for each
/// locale your application supports, add a new item and select the locale
/// you wish to add from the pop-up menu in the Value field. This list should
/// be consistent with the languages listed in the AppLocalizations.supportedLocales
/// property.
abstract class AppLocalizations {
  AppLocalizations(String locale)
    : localeName = intl.Intl.canonicalizedLocale(locale.toString());

  final String localeName;

  static AppLocalizations? of(BuildContext context) {
    return Localizations.of<AppLocalizations>(context, AppLocalizations);
  }

  static const LocalizationsDelegate<AppLocalizations> delegate =
      _AppLocalizationsDelegate();

  /// A list of this localizations delegate along with the default localizations
  /// delegates.
  ///
  /// Returns a list of localizations delegates containing this delegate along with
  /// GlobalMaterialLocalizations.delegate, GlobalCupertinoLocalizations.delegate,
  /// and GlobalWidgetsLocalizations.delegate.
  ///
  /// Additional delegates can be added by appending to this list in
  /// MaterialApp. This list does not have to be used at all if a custom list
  /// of delegates is preferred or required.
  static const List<LocalizationsDelegate<dynamic>> localizationsDelegates =
      <LocalizationsDelegate<dynamic>>[
        delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
      ];

  /// A list of this localizations delegate's supported locales.
  static const List<Locale> supportedLocales = <Locale>[
    Locale('bn'),
    Locale('en'),
    Locale('gu'),
    Locale('hi'),
    Locale('kn'),
    Locale('ml'),
    Locale('mr'),
    Locale('or'),
    Locale('pa'),
    Locale('ta'),
    Locale('te'),
  ];

  /// No description provided for @appTitle.
  ///
  /// In en, this message translates to:
  /// **'Career Path Guidance'**
  String get appTitle;

  /// No description provided for @home_goodMorning.
  ///
  /// In en, this message translates to:
  /// **'Good Morning'**
  String get home_goodMorning;

  /// No description provided for @home_goodAfternoon.
  ///
  /// In en, this message translates to:
  /// **'Good Afternoon'**
  String get home_goodAfternoon;

  /// No description provided for @home_goodEvening.
  ///
  /// In en, this message translates to:
  /// **'Good Evening'**
  String get home_goodEvening;

  /// No description provided for @home_searchTooltip.
  ///
  /// In en, this message translates to:
  /// **'Search'**
  String get home_searchTooltip;

  /// No description provided for @home_careerQuizTooltip.
  ///
  /// In en, this message translates to:
  /// **'Career Quiz'**
  String get home_careerQuizTooltip;

  /// No description provided for @home_tabForYou.
  ///
  /// In en, this message translates to:
  /// **'For You'**
  String get home_tabForYou;

  /// No description provided for @home_tabExplore.
  ///
  /// In en, this message translates to:
  /// **'Explore'**
  String get home_tabExplore;

  /// No description provided for @home_tabAiGuide.
  ///
  /// In en, this message translates to:
  /// **'AI Guide'**
  String get home_tabAiGuide;

  /// No description provided for @home_tabSaved.
  ///
  /// In en, this message translates to:
  /// **'Saved'**
  String get home_tabSaved;

  /// No description provided for @home_rateDialogTitle.
  ///
  /// In en, this message translates to:
  /// **'Enjoying CareerPath?'**
  String get home_rateDialogTitle;

  /// No description provided for @home_rateDialogContent.
  ///
  /// In en, this message translates to:
  /// **'If you find this app helpful, please take a moment to rate us on the Play Store.'**
  String get home_rateDialogContent;

  /// No description provided for @home_rateDialogDontAskAgain.
  ///
  /// In en, this message translates to:
  /// **'Don\'t Ask Again'**
  String get home_rateDialogDontAskAgain;

  /// No description provided for @home_rateDialogNotNow.
  ///
  /// In en, this message translates to:
  /// **'Not Now'**
  String get home_rateDialogNotNow;

  /// No description provided for @home_rateDialogRateNow.
  ///
  /// In en, this message translates to:
  /// **'Rate Now'**
  String get home_rateDialogRateNow;

  /// No description provided for @onboarding_skip.
  ///
  /// In en, this message translates to:
  /// **'Skip'**
  String get onboarding_skip;

  /// No description provided for @onboarding_next.
  ///
  /// In en, this message translates to:
  /// **'Next'**
  String get onboarding_next;

  /// No description provided for @onboarding_getStarted.
  ///
  /// In en, this message translates to:
  /// **'Get Started'**
  String get onboarding_getStarted;

  /// No description provided for @onboarding_page1Title.
  ///
  /// In en, this message translates to:
  /// **'Explore Career Paths'**
  String get onboarding_page1Title;

  /// No description provided for @onboarding_page1Description.
  ///
  /// In en, this message translates to:
  /// **'Browse through Science, Commerce, and Art streams to discover career options that match your interests.'**
  String get onboarding_page1Description;

  /// No description provided for @onboarding_page2Title.
  ///
  /// In en, this message translates to:
  /// **'Save & Compare'**
  String get onboarding_page2Title;

  /// No description provided for @onboarding_page2Description.
  ///
  /// In en, this message translates to:
  /// **'Bookmark careers you like, search across all paths, and share discoveries with friends.'**
  String get onboarding_page2Description;

  /// No description provided for @onboarding_page3Title.
  ///
  /// In en, this message translates to:
  /// **'Find Your Future'**
  String get onboarding_page3Title;

  /// No description provided for @onboarding_page3Description.
  ///
  /// In en, this message translates to:
  /// **'Get details on top institutes, recommended books, and job sectors for every career endpoint.'**
  String get onboarding_page3Description;

  /// No description provided for @profile_editProfileTitle.
  ///
  /// In en, this message translates to:
  /// **'Edit Profile'**
  String get profile_editProfileTitle;

  /// No description provided for @profile_welcomeTitle.
  ///
  /// In en, this message translates to:
  /// **'Welcome!'**
  String get profile_welcomeTitle;

  /// No description provided for @profile_updateDetailsTitle.
  ///
  /// In en, this message translates to:
  /// **'Update your details'**
  String get profile_updateDetailsTitle;

  /// No description provided for @profile_updateDetailsSubtitle.
  ///
  /// In en, this message translates to:
  /// **'Keep your profile up to date'**
  String get profile_updateDetailsSubtitle;

  /// No description provided for @profile_welcomeSubtitle.
  ///
  /// In en, this message translates to:
  /// **'Tell us a bit about yourself to get\npersonalized career suggestions'**
  String get profile_welcomeSubtitle;

  /// No description provided for @profile_yourName.
  ///
  /// In en, this message translates to:
  /// **'Your Name'**
  String get profile_yourName;

  /// No description provided for @profile_enterYourName.
  ///
  /// In en, this message translates to:
  /// **'Enter your name'**
  String get profile_enterYourName;

  /// No description provided for @profile_nameValidationError.
  ///
  /// In en, this message translates to:
  /// **'Please enter your name'**
  String get profile_nameValidationError;

  /// No description provided for @profile_yourStream.
  ///
  /// In en, this message translates to:
  /// **'Your 10+2 Stream'**
  String get profile_yourStream;

  /// No description provided for @profile_selectStreamError.
  ///
  /// In en, this message translates to:
  /// **'Please select a stream'**
  String get profile_selectStreamError;

  /// No description provided for @profile_streamScience.
  ///
  /// In en, this message translates to:
  /// **'Science'**
  String get profile_streamScience;

  /// No description provided for @profile_streamScienceDesc.
  ///
  /// In en, this message translates to:
  /// **'Physics, Chemistry, Biology, Math'**
  String get profile_streamScienceDesc;

  /// No description provided for @profile_streamCommerce.
  ///
  /// In en, this message translates to:
  /// **'Commerce'**
  String get profile_streamCommerce;

  /// No description provided for @profile_streamCommerceDesc.
  ///
  /// In en, this message translates to:
  /// **'Accounting, Economics, Business'**
  String get profile_streamCommerceDesc;

  /// No description provided for @profile_streamArt.
  ///
  /// In en, this message translates to:
  /// **'Art'**
  String get profile_streamArt;

  /// No description provided for @profile_streamArtDesc.
  ///
  /// In en, this message translates to:
  /// **'Literature, History, Fine Arts'**
  String get profile_streamArtDesc;

  /// No description provided for @profile_appearance.
  ///
  /// In en, this message translates to:
  /// **'Appearance'**
  String get profile_appearance;

  /// No description provided for @profile_themeSystem.
  ///
  /// In en, this message translates to:
  /// **'System'**
  String get profile_themeSystem;

  /// No description provided for @profile_themeLight.
  ///
  /// In en, this message translates to:
  /// **'Light'**
  String get profile_themeLight;

  /// No description provided for @profile_themeDark.
  ///
  /// In en, this message translates to:
  /// **'Dark'**
  String get profile_themeDark;

  /// No description provided for @profile_language.
  ///
  /// In en, this message translates to:
  /// **'Language'**
  String get profile_language;

  /// No description provided for @profile_sendFeedback.
  ///
  /// In en, this message translates to:
  /// **'Send Feedback'**
  String get profile_sendFeedback;

  /// No description provided for @profile_sendFeedbackSubtitle.
  ///
  /// In en, this message translates to:
  /// **'Bug reports, feature requests & more'**
  String get profile_sendFeedbackSubtitle;

  /// No description provided for @profile_updateProfile.
  ///
  /// In en, this message translates to:
  /// **'Update Profile'**
  String get profile_updateProfile;

  /// No description provided for @profile_getStarted.
  ///
  /// In en, this message translates to:
  /// **'Get Started'**
  String get profile_getStarted;

  /// No description provided for @profile_skipForNow.
  ///
  /// In en, this message translates to:
  /// **'Skip for now'**
  String get profile_skipForNow;

  /// No description provided for @profile_saveError.
  ///
  /// In en, this message translates to:
  /// **'Failed to save profile. Please try again.'**
  String get profile_saveError;

  /// No description provided for @profile_developedBy.
  ///
  /// In en, this message translates to:
  /// **'Developed by '**
  String get profile_developedBy;

  /// No description provided for @profile_under.
  ///
  /// In en, this message translates to:
  /// **' under '**
  String get profile_under;

  /// No description provided for @profile_sola.
  ///
  /// In en, this message translates to:
  /// **' (SoLA)'**
  String get profile_sola;

  /// No description provided for @quiz_title.
  ///
  /// In en, this message translates to:
  /// **'Career Quiz'**
  String get quiz_title;

  /// No description provided for @quiz_resultsTitle.
  ///
  /// In en, this message translates to:
  /// **'Your Results'**
  String get quiz_resultsTitle;

  /// No description provided for @quiz_topCareerAreas.
  ///
  /// In en, this message translates to:
  /// **'Your Top Career Areas'**
  String get quiz_topCareerAreas;

  /// No description provided for @quiz_retake.
  ///
  /// In en, this message translates to:
  /// **'Retake'**
  String get quiz_retake;

  /// No description provided for @quiz_share.
  ///
  /// In en, this message translates to:
  /// **'Share'**
  String get quiz_share;

  /// No description provided for @quiz_shareHeader.
  ///
  /// In en, this message translates to:
  /// **'My CareerPath Quiz Results!\n\n'**
  String get quiz_shareHeader;

  /// No description provided for @quiz_shareFooter.
  ///
  /// In en, this message translates to:
  /// **'\nTake the quiz on CareerPath app!'**
  String get quiz_shareFooter;

  /// No description provided for @quiz_q1.
  ///
  /// In en, this message translates to:
  /// **'What kind of activity excites you most?'**
  String get quiz_q1;

  /// No description provided for @quiz_q1Opt1.
  ///
  /// In en, this message translates to:
  /// **'Experimenting and building things'**
  String get quiz_q1Opt1;

  /// No description provided for @quiz_q1Opt2.
  ///
  /// In en, this message translates to:
  /// **'Solving puzzles and analyzing data'**
  String get quiz_q1Opt2;

  /// No description provided for @quiz_q1Opt3.
  ///
  /// In en, this message translates to:
  /// **'Creating art, music, or stories'**
  String get quiz_q1Opt3;

  /// No description provided for @quiz_q1Opt4.
  ///
  /// In en, this message translates to:
  /// **'Leading teams and organizing events'**
  String get quiz_q1Opt4;

  /// No description provided for @quiz_q2.
  ///
  /// In en, this message translates to:
  /// **'Which subject do you enjoy the most?'**
  String get quiz_q2;

  /// No description provided for @quiz_q2Opt1.
  ///
  /// In en, this message translates to:
  /// **'Physics or Mathematics'**
  String get quiz_q2Opt1;

  /// No description provided for @quiz_q2Opt2.
  ///
  /// In en, this message translates to:
  /// **'Biology or Chemistry'**
  String get quiz_q2Opt2;

  /// No description provided for @quiz_q2Opt3.
  ///
  /// In en, this message translates to:
  /// **'Economics or Business Studies'**
  String get quiz_q2Opt3;

  /// No description provided for @quiz_q2Opt4.
  ///
  /// In en, this message translates to:
  /// **'Languages or Social Studies'**
  String get quiz_q2Opt4;

  /// No description provided for @quiz_q3.
  ///
  /// In en, this message translates to:
  /// **'In a group project, you usually...'**
  String get quiz_q3;

  /// No description provided for @quiz_q3Opt1.
  ///
  /// In en, this message translates to:
  /// **'Do the technical or hands-on work'**
  String get quiz_q3Opt1;

  /// No description provided for @quiz_q3Opt2.
  ///
  /// In en, this message translates to:
  /// **'Research and gather information'**
  String get quiz_q3Opt2;

  /// No description provided for @quiz_q3Opt3.
  ///
  /// In en, this message translates to:
  /// **'Design the presentation or visuals'**
  String get quiz_q3Opt3;

  /// No description provided for @quiz_q3Opt4.
  ///
  /// In en, this message translates to:
  /// **'Coordinate and manage the team'**
  String get quiz_q3Opt4;

  /// No description provided for @quiz_q4.
  ///
  /// In en, this message translates to:
  /// **'What type of work environment appeals to you?'**
  String get quiz_q4;

  /// No description provided for @quiz_q4Opt1.
  ///
  /// In en, this message translates to:
  /// **'Lab, workshop, or tech office'**
  String get quiz_q4Opt1;

  /// No description provided for @quiz_q4Opt2.
  ///
  /// In en, this message translates to:
  /// **'Hospital, clinic, or research center'**
  String get quiz_q4Opt2;

  /// No description provided for @quiz_q4Opt3.
  ///
  /// In en, this message translates to:
  /// **'Studio, agency, or freelance'**
  String get quiz_q4Opt3;

  /// No description provided for @quiz_q4Opt4.
  ///
  /// In en, this message translates to:
  /// **'Corporate office or courtroom'**
  String get quiz_q4Opt4;

  /// No description provided for @quiz_q5.
  ///
  /// In en, this message translates to:
  /// **'Which skill are you most proud of?'**
  String get quiz_q5;

  /// No description provided for @quiz_q5Opt1.
  ///
  /// In en, this message translates to:
  /// **'Problem-solving and logical thinking'**
  String get quiz_q5Opt1;

  /// No description provided for @quiz_q5Opt2.
  ///
  /// In en, this message translates to:
  /// **'Attention to detail and patience'**
  String get quiz_q5Opt2;

  /// No description provided for @quiz_q5Opt3.
  ///
  /// In en, this message translates to:
  /// **'Creativity and imagination'**
  String get quiz_q5Opt3;

  /// No description provided for @quiz_q5Opt4.
  ///
  /// In en, this message translates to:
  /// **'Communication and persuasion'**
  String get quiz_q5Opt4;

  /// No description provided for @quiz_q6.
  ///
  /// In en, this message translates to:
  /// **'What would you watch a documentary about?'**
  String get quiz_q6;

  /// No description provided for @quiz_q6Opt1.
  ///
  /// In en, this message translates to:
  /// **'Space exploration or AI'**
  String get quiz_q6Opt1;

  /// No description provided for @quiz_q6Opt2.
  ///
  /// In en, this message translates to:
  /// **'Medical breakthroughs or nature'**
  String get quiz_q6Opt2;

  /// No description provided for @quiz_q6Opt3.
  ///
  /// In en, this message translates to:
  /// **'Film making or art history'**
  String get quiz_q6Opt3;

  /// No description provided for @quiz_q6Opt4.
  ///
  /// In en, this message translates to:
  /// **'Business empires or legal battles'**
  String get quiz_q6Opt4;

  /// No description provided for @quiz_q7.
  ///
  /// In en, this message translates to:
  /// **'Your ideal weekend project?'**
  String get quiz_q7;

  /// No description provided for @quiz_q7Opt1.
  ///
  /// In en, this message translates to:
  /// **'Building an app or fixing gadgets'**
  String get quiz_q7Opt1;

  /// No description provided for @quiz_q7Opt2.
  ///
  /// In en, this message translates to:
  /// **'Reading research papers or gardening'**
  String get quiz_q7Opt2;

  /// No description provided for @quiz_q7Opt3.
  ///
  /// In en, this message translates to:
  /// **'Painting, writing, or photography'**
  String get quiz_q7Opt3;

  /// No description provided for @quiz_q7Opt4.
  ///
  /// In en, this message translates to:
  /// **'Planning a startup or debating'**
  String get quiz_q7Opt4;

  /// No description provided for @quiz_q8.
  ///
  /// In en, this message translates to:
  /// **'Which impact matters most to you?'**
  String get quiz_q8;

  /// No description provided for @quiz_q8Opt1.
  ///
  /// In en, this message translates to:
  /// **'Innovating technology for the future'**
  String get quiz_q8Opt1;

  /// No description provided for @quiz_q8Opt2.
  ///
  /// In en, this message translates to:
  /// **'Saving lives and improving health'**
  String get quiz_q8Opt2;

  /// No description provided for @quiz_q8Opt3.
  ///
  /// In en, this message translates to:
  /// **'Inspiring people through art and culture'**
  String get quiz_q8Opt3;

  /// No description provided for @quiz_q8Opt4.
  ///
  /// In en, this message translates to:
  /// **'Building businesses and shaping policy'**
  String get quiz_q8Opt4;

  /// No description provided for @quiz_progressLabel.
  ///
  /// In en, this message translates to:
  /// **'{current}/{total}'**
  String quiz_progressLabel(int current, int total);

  /// No description provided for @bookmarks_noSavedTitle.
  ///
  /// In en, this message translates to:
  /// **'No saved paths yet'**
  String get bookmarks_noSavedTitle;

  /// No description provided for @bookmarks_noSavedSubtitle.
  ///
  /// In en, this message translates to:
  /// **'Bookmark career paths you like\nand they\'ll appear here'**
  String get bookmarks_noSavedSubtitle;

  /// No description provided for @bookmarks_savedCareerPath.
  ///
  /// In en, this message translates to:
  /// **'Saved career path'**
  String get bookmarks_savedCareerPath;

  /// No description provided for @bookmarks_removeBookmark.
  ///
  /// In en, this message translates to:
  /// **'Remove bookmark'**
  String get bookmarks_removeBookmark;

  /// No description provided for @bookmarks_selectToCompare.
  ///
  /// In en, this message translates to:
  /// **'Select 2-3 paths to compare'**
  String get bookmarks_selectToCompare;

  /// No description provided for @bookmarks_savedPathsCount.
  ///
  /// In en, this message translates to:
  /// **'{count} saved paths'**
  String bookmarks_savedPathsCount(int count);

  /// No description provided for @bookmarks_cancel.
  ///
  /// In en, this message translates to:
  /// **'Cancel'**
  String get bookmarks_cancel;

  /// No description provided for @bookmarks_compare.
  ///
  /// In en, this message translates to:
  /// **'Compare'**
  String get bookmarks_compare;

  /// No description provided for @bookmarks_compareNPaths.
  ///
  /// In en, this message translates to:
  /// **'Compare {count} paths'**
  String bookmarks_compareNPaths(int count);

  /// No description provided for @explore_failedToLoadData.
  ///
  /// In en, this message translates to:
  /// **'Failed to load data'**
  String get explore_failedToLoadData;

  /// No description provided for @explore_noStreamsTitle.
  ///
  /// In en, this message translates to:
  /// **'No streams available'**
  String get explore_noStreamsTitle;

  /// No description provided for @explore_noStreamsSubtitle.
  ///
  /// In en, this message translates to:
  /// **'Check back later for career streams'**
  String get explore_noStreamsSubtitle;

  /// No description provided for @explore_categoriesCount.
  ///
  /// In en, this message translates to:
  /// **'{count} categories'**
  String explore_categoriesCount(int count);

  /// No description provided for @explore_subPathsCount.
  ///
  /// In en, this message translates to:
  /// **'{count} sub-paths'**
  String explore_subPathsCount(int count);

  /// No description provided for @explore_serverDown.
  ///
  /// In en, this message translates to:
  /// **'Server is down.\nPlease try again later.'**
  String get explore_serverDown;

  /// No description provided for @explore_failedToLoadCategories.
  ///
  /// In en, this message translates to:
  /// **'Failed to load categories'**
  String get explore_failedToLoadCategories;

  /// No description provided for @explore_noCategoriesAvailable.
  ///
  /// In en, this message translates to:
  /// **'No categories available'**
  String get explore_noCategoriesAvailable;

  /// No description provided for @suggestions_personalizeTitle.
  ///
  /// In en, this message translates to:
  /// **'Personalize your feed'**
  String get suggestions_personalizeTitle;

  /// No description provided for @suggestions_personalizeSubtitle.
  ///
  /// In en, this message translates to:
  /// **'Complete your profile to see career\nsuggestions tailored just for you'**
  String get suggestions_personalizeSubtitle;

  /// No description provided for @suggestions_setUpProfile.
  ///
  /// In en, this message translates to:
  /// **'Set Up Profile'**
  String get suggestions_setUpProfile;

  /// No description provided for @suggestions_noPathsTitle.
  ///
  /// In en, this message translates to:
  /// **'No paths yet'**
  String get suggestions_noPathsTitle;

  /// No description provided for @suggestions_noPathsSubtitle.
  ///
  /// In en, this message translates to:
  /// **'Career categories for your stream\nwill appear here soon'**
  String get suggestions_noPathsSubtitle;

  /// No description provided for @suggestions_refresh.
  ///
  /// In en, this message translates to:
  /// **'Refresh'**
  String get suggestions_refresh;

  /// No description provided for @suggestions_recentlyViewed.
  ///
  /// In en, this message translates to:
  /// **'Recently Viewed'**
  String get suggestions_recentlyViewed;

  /// No description provided for @suggestions_streamLabel.
  ///
  /// In en, this message translates to:
  /// **'{stream} Stream'**
  String suggestions_streamLabel(String stream);

  /// No description provided for @suggestions_careerPathsAvailable.
  ///
  /// In en, this message translates to:
  /// **'{count} career paths available'**
  String suggestions_careerPathsAvailable(int count);

  /// No description provided for @suggestions_exploredProgress.
  ///
  /// In en, this message translates to:
  /// **'{visited} of {total} explored'**
  String suggestions_exploredProgress(int visited, int total);

  /// No description provided for @suggestions_pathsAvailable.
  ///
  /// In en, this message translates to:
  /// **'{count} paths available'**
  String suggestions_pathsAvailable(int count);

  /// No description provided for @suggestions_connectionError.
  ///
  /// In en, this message translates to:
  /// **'Failed to connect to server. Check your connection and retry.'**
  String get suggestions_connectionError;

  /// No description provided for @ai_title.
  ///
  /// In en, this message translates to:
  /// **'CareerPath AI Guide'**
  String get ai_title;

  /// No description provided for @ai_subtitle.
  ///
  /// In en, this message translates to:
  /// **'Ask about your career path'**
  String get ai_subtitle;

  /// No description provided for @ai_scopeNotice.
  ///
  /// In en, this message translates to:
  /// **'Answers use information available in CareerPath Explore. AI can make errors.'**
  String get ai_scopeNotice;

  /// No description provided for @ai_starterScience.
  ///
  /// In en, this message translates to:
  /// **'What can I do after 12th Science?'**
  String get ai_starterScience;

  /// No description provided for @ai_starterCompare.
  ///
  /// In en, this message translates to:
  /// **'What career options are available in Computer Science?'**
  String get ai_starterCompare;

  /// No description provided for @ai_starterDesign.
  ///
  /// In en, this message translates to:
  /// **'Show careers related to design'**
  String get ai_starterDesign;

  /// No description provided for @ai_inputHint.
  ///
  /// In en, this message translates to:
  /// **'Ask about courses or careers...'**
  String get ai_inputHint;

  /// No description provided for @ai_newChat.
  ///
  /// In en, this message translates to:
  /// **'New chat'**
  String get ai_newChat;

  /// No description provided for @ai_clearChat.
  ///
  /// In en, this message translates to:
  /// **'Clear chat'**
  String get ai_clearChat;

  /// No description provided for @ai_newChatTitle.
  ///
  /// In en, this message translates to:
  /// **'Start a new chat?'**
  String get ai_newChatTitle;

  /// No description provided for @ai_newChatMessage.
  ///
  /// In en, this message translates to:
  /// **'This conversation is not saved and cannot be recovered.'**
  String get ai_newChatMessage;

  /// No description provided for @ai_cancel.
  ///
  /// In en, this message translates to:
  /// **'Cancel'**
  String get ai_cancel;

  /// No description provided for @ai_startNew.
  ///
  /// In en, this message translates to:
  /// **'Start new chat'**
  String get ai_startNew;

  /// No description provided for @ai_checkingData.
  ///
  /// In en, this message translates to:
  /// **'AI is exploring your career path...'**
  String get ai_checkingData;

  /// No description provided for @ai_voiceInputStart.
  ///
  /// In en, this message translates to:
  /// **'Speak your question'**
  String get ai_voiceInputStart;

  /// No description provided for @ai_voiceInputStop.
  ///
  /// In en, this message translates to:
  /// **'Stop listening'**
  String get ai_voiceInputStop;

  /// No description provided for @ai_voiceListening.
  ///
  /// In en, this message translates to:
  /// **'Listening...'**
  String get ai_voiceListening;

  /// No description provided for @ai_voiceUnavailable.
  ///
  /// In en, this message translates to:
  /// **'Voice input is unavailable. Check microphone permission and try again.'**
  String get ai_voiceUnavailable;

  /// No description provided for @ai_voiceError.
  ///
  /// In en, this message translates to:
  /// **'I couldn\'t hear that. Please try again.'**
  String get ai_voiceError;

  /// No description provided for @ai_readAloud.
  ///
  /// In en, this message translates to:
  /// **'Read response aloud'**
  String get ai_readAloud;

  /// No description provided for @ai_stopReading.
  ///
  /// In en, this message translates to:
  /// **'Stop reading'**
  String get ai_stopReading;

  /// No description provided for @ai_readAloudUnavailable.
  ///
  /// In en, this message translates to:
  /// **'Audio playback is unavailable on this device.'**
  String get ai_readAloudUnavailable;

  /// No description provided for @ai_errorMessage.
  ///
  /// In en, this message translates to:
  /// **'AI Guide is temporarily unavailable. Explore is still available.'**
  String get ai_errorMessage;

  /// No description provided for @ai_retry.
  ///
  /// In en, this message translates to:
  /// **'Retry'**
  String get ai_retry;

  /// No description provided for @ai_openExplore.
  ///
  /// In en, this message translates to:
  /// **'Open Explore'**
  String get ai_openExplore;

  /// No description provided for @ai_copy.
  ///
  /// In en, this message translates to:
  /// **'Copy response'**
  String get ai_copy;

  /// No description provided for @ai_copied.
  ///
  /// In en, this message translates to:
  /// **'Response copied'**
  String get ai_copied;

  /// No description provided for @ai_stop.
  ///
  /// In en, this message translates to:
  /// **'Stop response'**
  String get ai_stop;

  /// No description provided for @ai_sources.
  ///
  /// In en, this message translates to:
  /// **'Sources'**
  String get ai_sources;

  /// No description provided for @ai_blockedTitle.
  ///
  /// In en, this message translates to:
  /// **'Chat temporarily blocked'**
  String get ai_blockedTitle;

  /// No description provided for @ai_blockedMessage.
  ///
  /// In en, this message translates to:
  /// **'Please try again later. You can continue browsing career paths in Explore.'**
  String get ai_blockedMessage;

  /// No description provided for @ai_messageTooLong.
  ///
  /// In en, this message translates to:
  /// **'Keep your message under {count} characters.'**
  String ai_messageTooLong(int count);

  /// No description provided for @search_hint.
  ///
  /// In en, this message translates to:
  /// **'Search careers or institutes…'**
  String get search_hint;

  /// No description provided for @search_emptyTitle.
  ///
  /// In en, this message translates to:
  /// **'Search careers'**
  String get search_emptyTitle;

  /// No description provided for @search_emptySubtitle.
  ///
  /// In en, this message translates to:
  /// **'Type to search all careers\nand institutes'**
  String get search_emptySubtitle;

  /// No description provided for @search_noResultsTitle.
  ///
  /// In en, this message translates to:
  /// **'No results'**
  String get search_noResultsTitle;

  /// No description provided for @search_noResultsSubtitle.
  ///
  /// In en, this message translates to:
  /// **'Try a different search term\nor explore more paths first'**
  String get search_noResultsSubtitle;

  /// No description provided for @search_careerEndpoint.
  ///
  /// In en, this message translates to:
  /// **'Career endpoint'**
  String get search_careerEndpoint;

  /// No description provided for @search_optionsAhead.
  ///
  /// In en, this message translates to:
  /// **'{count} options ahead'**
  String search_optionsAhead(int count);

  /// No description provided for @resource_filterTooltip.
  ///
  /// In en, this message translates to:
  /// **'Filter'**
  String get resource_filterTooltip;

  /// No description provided for @resource_filterLocationTitle.
  ///
  /// In en, this message translates to:
  /// **'Filter by location'**
  String get resource_filterLocationTitle;

  /// No description provided for @resource_filterSearchHint.
  ///
  /// In en, this message translates to:
  /// **'Search locations...'**
  String get resource_filterSearchHint;

  /// No description provided for @resource_filterClear.
  ///
  /// In en, this message translates to:
  /// **'Clear'**
  String get resource_filterClear;

  /// No description provided for @resource_filterApply.
  ///
  /// In en, this message translates to:
  /// **'Apply filters'**
  String get resource_filterApply;

  /// No description provided for @resource_filterAllLocations.
  ///
  /// In en, this message translates to:
  /// **'All locations'**
  String get resource_filterAllLocations;

  /// No description provided for @resource_filterSelectedCount.
  ///
  /// In en, this message translates to:
  /// **'{count} selected'**
  String resource_filterSelectedCount(int count);

  /// No description provided for @sub_careerEndpoint.
  ///
  /// In en, this message translates to:
  /// **'Career endpoint'**
  String get sub_careerEndpoint;

  /// No description provided for @sub_optionsAhead.
  ///
  /// In en, this message translates to:
  /// **'{count} options ahead'**
  String sub_optionsAhead(int count);

  /// No description provided for @sub_removeBookmark.
  ///
  /// In en, this message translates to:
  /// **'Remove bookmark'**
  String get sub_removeBookmark;

  /// No description provided for @sub_saveCareerPath.
  ///
  /// In en, this message translates to:
  /// **'Save career path'**
  String get sub_saveCareerPath;

  /// No description provided for @sub_shareTooltip.
  ///
  /// In en, this message translates to:
  /// **'Share'**
  String get sub_shareTooltip;

  /// No description provided for @sub_finalCareerOption.
  ///
  /// In en, this message translates to:
  /// **'Final Career Option'**
  String get sub_finalCareerOption;

  /// No description provided for @sub_recommendedBooks.
  ///
  /// In en, this message translates to:
  /// **'Recommended Books'**
  String get sub_recommendedBooks;

  /// No description provided for @sub_noBooksAvailable.
  ///
  /// In en, this message translates to:
  /// **'No books available'**
  String get sub_noBooksAvailable;

  /// No description provided for @sub_booksCount.
  ///
  /// In en, this message translates to:
  /// **'{count} books'**
  String sub_booksCount(int count);

  /// No description provided for @sub_institutesCount.
  ///
  /// In en, this message translates to:
  /// **'{count, plural, one{1 institute} other{{count} institutes}}'**
  String sub_institutesCount(int count);

  /// No description provided for @sub_jobSectors.
  ///
  /// In en, this message translates to:
  /// **'Job Sectors'**
  String get sub_jobSectors;

  /// No description provided for @sub_noSectorsAvailable.
  ///
  /// In en, this message translates to:
  /// **'No sectors available'**
  String get sub_noSectorsAvailable;

  /// No description provided for @sub_sectorsCount.
  ///
  /// In en, this message translates to:
  /// **'{count} sectors'**
  String sub_sectorsCount(int count);

  /// No description provided for @sub_moreDetailsSoonTitle.
  ///
  /// In en, this message translates to:
  /// **'More details coming soon!'**
  String get sub_moreDetailsSoonTitle;

  /// No description provided for @sub_moreDetailsSoonSubtitle.
  ///
  /// In en, this message translates to:
  /// **'Resources for this career path\nare being curated'**
  String get sub_moreDetailsSoonSubtitle;

  /// No description provided for @sub_serverDownError.
  ///
  /// In en, this message translates to:
  /// **'Server is down.\nPlease try again later.'**
  String get sub_serverDownError;

  /// No description provided for @sub_loadError.
  ///
  /// In en, this message translates to:
  /// **'Error loading data.\nCheck your connection and try again.'**
  String get sub_loadError;

  /// No description provided for @sub_shareFooter.
  ///
  /// In en, this message translates to:
  /// **'\nExplore more on CareerPath app!'**
  String get sub_shareFooter;

  /// No description provided for @compare_title.
  ///
  /// In en, this message translates to:
  /// **'Compare Careers'**
  String get compare_title;

  /// No description provided for @compare_careerPath.
  ///
  /// In en, this message translates to:
  /// **'Career Path'**
  String get compare_careerPath;

  /// No description provided for @compare_jobSectors.
  ///
  /// In en, this message translates to:
  /// **'Job Sectors'**
  String get compare_jobSectors;

  /// No description provided for @compare_recommendedBooks.
  ///
  /// In en, this message translates to:
  /// **'Recommended Books'**
  String get compare_recommendedBooks;

  /// No description provided for @compare_noInstitutes.
  ///
  /// In en, this message translates to:
  /// **'No institutes'**
  String get compare_noInstitutes;

  /// No description provided for @compare_noSectors.
  ///
  /// In en, this message translates to:
  /// **'No sectors'**
  String get compare_noSectors;

  /// No description provided for @compare_noBooks.
  ///
  /// In en, this message translates to:
  /// **'No books'**
  String get compare_noBooks;

  /// No description provided for @compare_failedToLoadDetails.
  ///
  /// In en, this message translates to:
  /// **'Failed to load details'**
  String get compare_failedToLoadDetails;

  /// No description provided for @feedback_title.
  ///
  /// In en, this message translates to:
  /// **'Send Feedback'**
  String get feedback_title;

  /// No description provided for @feedback_ratingPrompt.
  ///
  /// In en, this message translates to:
  /// **'How would you rate this app?'**
  String get feedback_ratingPrompt;

  /// No description provided for @feedback_category.
  ///
  /// In en, this message translates to:
  /// **'Category'**
  String get feedback_category;

  /// No description provided for @feedback_yourMessage.
  ///
  /// In en, this message translates to:
  /// **'Your Message'**
  String get feedback_yourMessage;

  /// No description provided for @feedback_messageHint.
  ///
  /// In en, this message translates to:
  /// **'Tell us what you think...'**
  String get feedback_messageHint;

  /// No description provided for @feedback_messageValidation.
  ///
  /// In en, this message translates to:
  /// **'Please enter at least 10 characters'**
  String get feedback_messageValidation;

  /// No description provided for @feedback_submit.
  ///
  /// In en, this message translates to:
  /// **'Submit Feedback'**
  String get feedback_submit;

  /// No description provided for @feedback_selectRating.
  ///
  /// In en, this message translates to:
  /// **'Please select a rating'**
  String get feedback_selectRating;

  /// No description provided for @feedback_thanks.
  ///
  /// In en, this message translates to:
  /// **'Thanks for your feedback!'**
  String get feedback_thanks;

  /// No description provided for @feedback_noEmailApp.
  ///
  /// In en, this message translates to:
  /// **'No email app found. Please install one or email us directly.'**
  String get feedback_noEmailApp;

  /// No description provided for @feedback_categoryBug.
  ///
  /// In en, this message translates to:
  /// **'Bug Report'**
  String get feedback_categoryBug;

  /// No description provided for @feedback_categoryFeature.
  ///
  /// In en, this message translates to:
  /// **'Feature Request'**
  String get feedback_categoryFeature;

  /// No description provided for @feedback_categoryOther.
  ///
  /// In en, this message translates to:
  /// **'Other'**
  String get feedback_categoryOther;

  /// No description provided for @common_oops.
  ///
  /// In en, this message translates to:
  /// **'Oops!'**
  String get common_oops;

  /// No description provided for @common_somethingWentWrong.
  ///
  /// In en, this message translates to:
  /// **'Something went wrong'**
  String get common_somethingWentWrong;

  /// No description provided for @common_tryAgain.
  ///
  /// In en, this message translates to:
  /// **'Try Again'**
  String get common_tryAgain;

  /// No description provided for @common_noInternetConnection.
  ///
  /// In en, this message translates to:
  /// **'No Internet Connection'**
  String get common_noInternetConnection;

  /// No description provided for @common_noneAvailableYet.
  ///
  /// In en, this message translates to:
  /// **'None available yet'**
  String get common_noneAvailableYet;

  /// No description provided for @common_byAuthor.
  ///
  /// In en, this message translates to:
  /// **'by {author}'**
  String common_byAuthor(String author);

  /// No description provided for @common_viewBook.
  ///
  /// In en, this message translates to:
  /// **'View book'**
  String get common_viewBook;

  /// No description provided for @common_visitWebsite.
  ///
  /// In en, this message translates to:
  /// **'Visit website'**
  String get common_visitWebsite;

  /// No description provided for @ai_voiceTalk.
  ///
  /// In en, this message translates to:
  /// **'Talk'**
  String get ai_voiceTalk;

  /// No description provided for @ai_voiceTalkTooltip.
  ///
  /// In en, this message translates to:
  /// **'Start a voice conversation'**
  String get ai_voiceTalkTooltip;

  /// No description provided for @ai_voiceEnd.
  ///
  /// In en, this message translates to:
  /// **'End voice conversation'**
  String get ai_voiceEnd;

  /// No description provided for @ai_voiceConnecting.
  ///
  /// In en, this message translates to:
  /// **'Connecting…'**
  String get ai_voiceConnecting;

  /// No description provided for @ai_voiceReconnecting.
  ///
  /// In en, this message translates to:
  /// **'Reconnecting…'**
  String get ai_voiceReconnecting;

  /// No description provided for @ai_voiceLiveListening.
  ///
  /// In en, this message translates to:
  /// **'Listening… ask your question'**
  String get ai_voiceLiveListening;

  /// No description provided for @ai_voiceThinking.
  ///
  /// In en, this message translates to:
  /// **'Thinking…'**
  String get ai_voiceThinking;

  /// No description provided for @ai_voiceAnswering.
  ///
  /// In en, this message translates to:
  /// **'Answering…'**
  String get ai_voiceAnswering;

  /// No description provided for @ai_voiceWelcome.
  ///
  /// In en, this message translates to:
  /// **'Hi! I am your CareerPath AI Guide.'**
  String get ai_voiceWelcome;

  /// No description provided for @ai_voiceWelcomeNamed.
  ///
  /// In en, this message translates to:
  /// **'Hi {name}! I am your CareerPath AI Guide.'**
  String ai_voiceWelcomeNamed(String name);

  /// No description provided for @ai_voiceSettings.
  ///
  /// In en, this message translates to:
  /// **'Voice settings'**
  String get ai_voiceSettings;

  /// No description provided for @ai_voiceInterruptions.
  ///
  /// In en, this message translates to:
  /// **'Allow interruptions'**
  String get ai_voiceInterruptions;

  /// No description provided for @ai_voiceInterruptionsHint.
  ///
  /// In en, this message translates to:
  /// **'Start speaking to stop the guide and ask something new.'**
  String get ai_voiceInterruptionsHint;

  /// No description provided for @ai_voiceSpokenAnswers.
  ///
  /// In en, this message translates to:
  /// **'Spoken answers'**
  String get ai_voiceSpokenAnswers;

  /// No description provided for @ai_voiceSpokenAnswersHint.
  ///
  /// In en, this message translates to:
  /// **'Turn off to read answers as text only.'**
  String get ai_voiceSpokenAnswersHint;

  /// No description provided for @ai_voiceChoose.
  ///
  /// In en, this message translates to:
  /// **'Guide voice'**
  String get ai_voiceChoose;

  /// No description provided for @ai_voicePreview.
  ///
  /// In en, this message translates to:
  /// **'Preview voice'**
  String get ai_voicePreview;

  /// No description provided for @ai_voicePreviewUnavailable.
  ///
  /// In en, this message translates to:
  /// **'Voice preview is unavailable right now.'**
  String get ai_voicePreviewUnavailable;

  /// No description provided for @ai_voiceConnectFailed.
  ///
  /// In en, this message translates to:
  /// **'Voice conversation couldn\'t start. Check your connection and try again.'**
  String get ai_voiceConnectFailed;

  /// No description provided for @ai_voiceNoResponse.
  ///
  /// In en, this message translates to:
  /// **'I couldn\'t get a response. Please ask again.'**
  String get ai_voiceNoResponse;

  /// No description provided for @ai_voiceIdleEnded.
  ///
  /// In en, this message translates to:
  /// **'Voice conversation ended after a minute of silence.'**
  String get ai_voiceIdleEnded;

  /// No description provided for @ai_voiceConnectionLost.
  ///
  /// In en, this message translates to:
  /// **'Voice connection was lost. Tap Talk to continue.'**
  String get ai_voiceConnectionLost;

  /// No description provided for @ai_voiceSourcesSummary.
  ///
  /// In en, this message translates to:
  /// **'Here\'s what we covered — tap to explore further:'**
  String get ai_voiceSourcesSummary;

  /// No description provided for @ai_voiceTypeInstead.
  ///
  /// In en, this message translates to:
  /// **'Type instead'**
  String get ai_voiceTypeInstead;

  /// No description provided for @ai_trendingTitle.
  ///
  /// In en, this message translates to:
  /// **'Trending questions'**
  String get ai_trendingTitle;

  /// No description provided for @ai_feedbackHelpful.
  ///
  /// In en, this message translates to:
  /// **'Helpful'**
  String get ai_feedbackHelpful;

  /// No description provided for @ai_feedbackNotHelpful.
  ///
  /// In en, this message translates to:
  /// **'Not helpful'**
  String get ai_feedbackNotHelpful;

  /// No description provided for @ai_feedbackTitle.
  ///
  /// In en, this message translates to:
  /// **'What could be better?'**
  String get ai_feedbackTitle;

  /// No description provided for @ai_feedbackReasonWrong.
  ///
  /// In en, this message translates to:
  /// **'Not accurate'**
  String get ai_feedbackReasonWrong;

  /// No description provided for @ai_feedbackReasonIrrelevant.
  ///
  /// In en, this message translates to:
  /// **'Not relevant'**
  String get ai_feedbackReasonIrrelevant;

  /// No description provided for @ai_feedbackReasonMissing.
  ///
  /// In en, this message translates to:
  /// **'Missing information'**
  String get ai_feedbackReasonMissing;

  /// No description provided for @ai_feedbackReasonUnclear.
  ///
  /// In en, this message translates to:
  /// **'Hard to understand'**
  String get ai_feedbackReasonUnclear;

  /// No description provided for @ai_feedbackCommentHint.
  ///
  /// In en, this message translates to:
  /// **'Tell us more (optional)'**
  String get ai_feedbackCommentHint;

  /// No description provided for @ai_feedbackSubmit.
  ///
  /// In en, this message translates to:
  /// **'Submit'**
  String get ai_feedbackSubmit;

  /// No description provided for @ai_feedbackThanks.
  ///
  /// In en, this message translates to:
  /// **'Thanks for your feedback!'**
  String get ai_feedbackThanks;

  /// No description provided for @ai_learnMore.
  ///
  /// In en, this message translates to:
  /// **'Learn more about this'**
  String get ai_learnMore;

  /// No description provided for @ai_openInExplore.
  ///
  /// In en, this message translates to:
  /// **'Open in Explore'**
  String get ai_openInExplore;

  /// No description provided for @institute_stepsTitle.
  ///
  /// In en, this message translates to:
  /// **'Steps'**
  String get institute_stepsTitle;

  /// No description provided for @institute_ladderTitle.
  ///
  /// In en, this message translates to:
  /// **'College ladder'**
  String get institute_ladderTitle;

  /// No description provided for @institute_locationFilterTooltip.
  ///
  /// In en, this message translates to:
  /// **'Filter by location'**
  String get institute_locationFilterTooltip;

  /// No description provided for @institute_ladderLoadError.
  ///
  /// In en, this message translates to:
  /// **'The institute ladder could not be loaded.'**
  String get institute_ladderLoadError;

  /// No description provided for @institute_noRouteData.
  ///
  /// In en, this message translates to:
  /// **'No route data is available yet.'**
  String get institute_noRouteData;

  /// No description provided for @institute_hidePrivateWithoutUgc.
  ///
  /// In en, this message translates to:
  /// **'Hide private institutions without UGC verification'**
  String get institute_hidePrivateWithoutUgc;

  /// No description provided for @institute_groupLabel.
  ///
  /// In en, this message translates to:
  /// **'Institution group'**
  String get institute_groupLabel;

  /// No description provided for @institute_familyLabel.
  ///
  /// In en, this message translates to:
  /// **'Institution family'**
  String get institute_familyLabel;

  /// No description provided for @institute_chooseProfessionalBody.
  ///
  /// In en, this message translates to:
  /// **'Choose the professional body'**
  String get institute_chooseProfessionalBody;

  /// No description provided for @institute_relevantExams.
  ///
  /// In en, this message translates to:
  /// **'Relevant examinations'**
  String get institute_relevantExams;

  /// No description provided for @institute_entryRoutes.
  ///
  /// In en, this message translates to:
  /// **'Entry routes'**
  String get institute_entryRoutes;

  /// No description provided for @institute_checkOfficialRoute.
  ///
  /// In en, this message translates to:
  /// **'Check the official route'**
  String get institute_checkOfficialRoute;

  /// No description provided for @institute_entryRequirementsVary.
  ///
  /// In en, this message translates to:
  /// **'Entry requirements vary by institution and programme.'**
  String get institute_entryRequirementsVary;

  /// No description provided for @institute_stepsAndEntryRoutes.
  ///
  /// In en, this message translates to:
  /// **'Steps and entry routes'**
  String get institute_stepsAndEntryRoutes;

  /// No description provided for @institute_caCmaCsNote.
  ///
  /// In en, this message translates to:
  /// **'CA, CMA and CS are separate qualifications. The entry routes above are alternatives, not consecutive exam stages.'**
  String get institute_caCmaCsNote;

  /// No description provided for @institute_allLabel.
  ///
  /// In en, this message translates to:
  /// **'All {label}'**
  String institute_allLabel(String label);

  /// No description provided for @institute_online.
  ///
  /// In en, this message translates to:
  /// **'Online'**
  String get institute_online;

  /// No description provided for @institute_allIndia.
  ///
  /// In en, this message translates to:
  /// **'All India'**
  String get institute_allIndia;

  /// No description provided for @institute_showingFilters.
  ///
  /// In en, this message translates to:
  /// **'Showing: {labels}'**
  String institute_showingFilters(String labels);

  /// No description provided for @institute_clear.
  ///
  /// In en, this message translates to:
  /// **'Clear'**
  String get institute_clear;

  /// No description provided for @institute_coverageInIndia.
  ///
  /// In en, this message translates to:
  /// **'{count} in India · {listed} listed'**
  String institute_coverageInIndia(int count, int listed);

  /// No description provided for @institute_coverageListed.
  ///
  /// In en, this message translates to:
  /// **'{count} listed'**
  String institute_coverageListed(int count);

  /// No description provided for @institute_noListedInTier.
  ///
  /// In en, this message translates to:
  /// **'No listed institutes in this tier for the selected filters.'**
  String get institute_noListedInTier;

  /// No description provided for @institute_mappedLocationDisclaimer.
  ///
  /// In en, this message translates to:
  /// **'Mapped from existing institute records; not independently verified.'**
  String get institute_mappedLocationDisclaimer;

  /// No description provided for @institute_notRanked.
  ///
  /// In en, this message translates to:
  /// **'Not ranked'**
  String get institute_notRanked;

  /// No description provided for @institute_top10.
  ///
  /// In en, this message translates to:
  /// **'Top 10 · {label}'**
  String institute_top10(String label);

  /// No description provided for @institute_nirfTop100.
  ///
  /// In en, this message translates to:
  /// **'NIRF Top 100 · {year}'**
  String institute_nirfTop100(int year);

  /// No description provided for @institute_ugcVerified.
  ///
  /// In en, this message translates to:
  /// **'UGC verified ✓'**
  String get institute_ugcVerified;

  /// No description provided for @institute_ugcNotVerified.
  ///
  /// In en, this message translates to:
  /// **'Not UGC verified'**
  String get institute_ugcNotVerified;

  /// No description provided for @institute_ugcPending.
  ///
  /// In en, this message translates to:
  /// **'UGC verification pending'**
  String get institute_ugcPending;

  /// No description provided for @institute_locationUnavailable.
  ///
  /// In en, this message translates to:
  /// **'Location data is unavailable.'**
  String get institute_locationUnavailable;

  /// No description provided for @institute_studyLocation.
  ///
  /// In en, this message translates to:
  /// **'Study location'**
  String get institute_studyLocation;

  /// No description provided for @institute_stateOrUnionTerritory.
  ///
  /// In en, this message translates to:
  /// **'State / Union Territory'**
  String get institute_stateOrUnionTerritory;

  /// No description provided for @institute_district.
  ///
  /// In en, this message translates to:
  /// **'District'**
  String get institute_district;

  /// No description provided for @institute_cityTown.
  ///
  /// In en, this message translates to:
  /// **'City / Town'**
  String get institute_cityTown;

  /// No description provided for @institute_applyLocation.
  ///
  /// In en, this message translates to:
  /// **'Apply location'**
  String get institute_applyLocation;

  /// No description provided for @institute_collegeLadderSubtitle.
  ///
  /// In en, this message translates to:
  /// **'{count} institution tiers · compare by rank and location'**
  String institute_collegeLadderSubtitle(int count);

  /// No description provided for @institute_entryRoutesSummary.
  ///
  /// In en, this message translates to:
  /// **'Entry routes'**
  String get institute_entryRoutesSummary;

  /// No description provided for @institute_courseCount.
  ///
  /// In en, this message translates to:
  /// **'{count, plural, one{1 course} other{{count} courses}}'**
  String institute_courseCount(int count);

  /// No description provided for @institute_forCareer.
  ///
  /// In en, this message translates to:
  /// **'For {career} ({count})'**
  String institute_forCareer(String career, int count);

  /// No description provided for @institute_allCourses.
  ///
  /// In en, this message translates to:
  /// **'All courses ({count})'**
  String institute_allCourses(int count);

  /// No description provided for @institute_partialCourses.
  ///
  /// In en, this message translates to:
  /// **'Some of its courses ({count}). There may be more.'**
  String institute_partialCourses(int count);

  /// No description provided for @institute_showMore.
  ///
  /// In en, this message translates to:
  /// **'Show more'**
  String get institute_showMore;

  /// No description provided for @institute_showAll.
  ///
  /// In en, this message translates to:
  /// **'Show all {count}'**
  String institute_showAll(int count);

  /// No description provided for @institute_noCourseDetails.
  ///
  /// In en, this message translates to:
  /// **'Course details not available yet'**
  String get institute_noCourseDetails;

  /// No description provided for @institute_approvalNotChecked.
  ///
  /// In en, this message translates to:
  /// **'Approval status not checked'**
  String get institute_approvalNotChecked;

  /// No description provided for @course_level.
  ///
  /// In en, this message translates to:
  /// **'Level'**
  String get course_level;

  /// No description provided for @course_duration.
  ///
  /// In en, this message translates to:
  /// **'Duration'**
  String get course_duration;

  /// No description provided for @course_mode.
  ///
  /// In en, this message translates to:
  /// **'Study mode'**
  String get course_mode;

  /// No description provided for @course_eligibility.
  ///
  /// In en, this message translates to:
  /// **'Eligibility'**
  String get course_eligibility;

  /// No description provided for @course_levelUg.
  ///
  /// In en, this message translates to:
  /// **'Undergraduate'**
  String get course_levelUg;

  /// No description provided for @course_levelIntegrated.
  ///
  /// In en, this message translates to:
  /// **'Integrated'**
  String get course_levelIntegrated;

  /// No description provided for @course_levelPg.
  ///
  /// In en, this message translates to:
  /// **'Postgraduate'**
  String get course_levelPg;

  /// No description provided for @course_levelPgDiploma.
  ///
  /// In en, this message translates to:
  /// **'Postgraduate diploma'**
  String get course_levelPgDiploma;

  /// No description provided for @course_levelFellowship.
  ///
  /// In en, this message translates to:
  /// **'Fellowship or super-speciality'**
  String get course_levelFellowship;

  /// No description provided for @course_levelDoctoral.
  ///
  /// In en, this message translates to:
  /// **'Doctoral'**
  String get course_levelDoctoral;

  /// No description provided for @course_levelDiploma.
  ///
  /// In en, this message translates to:
  /// **'Diploma'**
  String get course_levelDiploma;

  /// No description provided for @course_levelCertificate.
  ///
  /// In en, this message translates to:
  /// **'Certificate'**
  String get course_levelCertificate;

  /// No description provided for @course_levelOther.
  ///
  /// In en, this message translates to:
  /// **'Other courses'**
  String get course_levelOther;

  /// No description provided for @course_modeOnline.
  ///
  /// In en, this message translates to:
  /// **'Online'**
  String get course_modeOnline;

  /// No description provided for @course_modeDistance.
  ///
  /// In en, this message translates to:
  /// **'Distance'**
  String get course_modeDistance;

  /// No description provided for @course_modeBlended.
  ///
  /// In en, this message translates to:
  /// **'Blended'**
  String get course_modeBlended;

  /// No description provided for @course_modePartTime.
  ///
  /// In en, this message translates to:
  /// **'Part-time'**
  String get course_modePartTime;

  /// No description provided for @course_modeFullTime.
  ///
  /// In en, this message translates to:
  /// **'Full-time'**
  String get course_modeFullTime;

  /// No description provided for @course_modeEvening.
  ///
  /// In en, this message translates to:
  /// **'Evening'**
  String get course_modeEvening;

  /// No description provided for @course_modeOnCampus.
  ///
  /// In en, this message translates to:
  /// **'On campus'**
  String get course_modeOnCampus;

  /// No description provided for @course_years.
  ///
  /// In en, this message translates to:
  /// **'{count, plural, one{1 year} other{{count} years}}'**
  String course_years(int count);

  /// No description provided for @course_months.
  ///
  /// In en, this message translates to:
  /// **'{count, plural, one{1 month} other{{count} months}}'**
  String course_months(int count);

  /// No description provided for @course_officialSource.
  ///
  /// In en, this message translates to:
  /// **'Official source'**
  String get course_officialSource;

  /// No description provided for @course_officialSourcePdf.
  ///
  /// In en, this message translates to:
  /// **'Official source (PDF)'**
  String get course_officialSourcePdf;

  /// No description provided for @course_programmeFamily.
  ///
  /// In en, this message translates to:
  /// **'Group of programmes'**
  String get course_programmeFamily;

  /// No description provided for @course_checkOfficial.
  ///
  /// In en, this message translates to:
  /// **'Check eligibility, fees and dates on the official page.'**
  String get course_checkOfficial;

  /// No description provided for @common_linkFailed.
  ///
  /// In en, this message translates to:
  /// **'This link could not be opened. Check your connection.'**
  String get common_linkFailed;

  /// No description provided for @institute_coursesForCareer.
  ///
  /// In en, this message translates to:
  /// **'{count, plural, one{1 course for this career} other{{count} courses for this career}}'**
  String institute_coursesForCareer(int count);

  /// No description provided for @sub_institutesAndCourses.
  ///
  /// In en, this message translates to:
  /// **'Institutes and courses'**
  String get sub_institutesAndCourses;

  /// No description provided for @institute_searchHint.
  ///
  /// In en, this message translates to:
  /// **'Search institutes or courses'**
  String get institute_searchHint;

  /// No description provided for @institute_stateChip.
  ///
  /// In en, this message translates to:
  /// **'State: {state}'**
  String institute_stateChip(String state);

  /// No description provided for @institute_studyLevel.
  ///
  /// In en, this message translates to:
  /// **'Study level'**
  String get institute_studyLevel;

  /// No description provided for @institute_shownOfTotal.
  ///
  /// In en, this message translates to:
  /// **'{shown} of {total} institutes'**
  String institute_shownOfTotal(int shown, int total);

  /// No description provided for @institute_withCourses.
  ///
  /// In en, this message translates to:
  /// **'With course details ({count})'**
  String institute_withCourses(int count);

  /// No description provided for @institute_withoutCourses.
  ///
  /// In en, this message translates to:
  /// **'No course listed for this career yet ({count})'**
  String institute_withoutCourses(int count);

  /// No description provided for @institute_noneInState.
  ///
  /// In en, this message translates to:
  /// **'No institutes listed in {state}'**
  String institute_noneInState(String state);

  /// No description provided for @institute_noneInStateHint.
  ///
  /// In en, this message translates to:
  /// **'{count, plural, one{1 institute for this career is listed in another state.} other{{count} institutes for this career are listed in other states.}}'**
  String institute_noneInStateHint(int count);

  /// No description provided for @institute_showAllIndia.
  ///
  /// In en, this message translates to:
  /// **'Show all India'**
  String get institute_showAllIndia;

  /// No description provided for @institute_clearFilters.
  ///
  /// In en, this message translates to:
  /// **'Clear filters'**
  String get institute_clearFilters;

  /// No description provided for @institute_ladderForDomain.
  ///
  /// In en, this message translates to:
  /// **'{domain} colleges by group and rank'**
  String institute_ladderForDomain(String domain);

  /// No description provided for @institute_noneInStateLadderHint.
  ///
  /// In en, this message translates to:
  /// **'{count, plural, one{1 college is listed in another state.} other{{count} colleges are listed in other states.}}'**
  String institute_noneInStateLadderHint(int count);

  /// No description provided for @institute_heading.
  ///
  /// In en, this message translates to:
  /// **'Institutes'**
  String get institute_heading;

  /// No description provided for @ai_openInstitute.
  ///
  /// In en, this message translates to:
  /// **'Open institute page'**
  String get ai_openInstitute;

  /// No description provided for @app_dataOpenFailed.
  ///
  /// In en, this message translates to:
  /// **'CareerPath could not open its data. Free some storage and try again.'**
  String get app_dataOpenFailed;
}

class _AppLocalizationsDelegate
    extends LocalizationsDelegate<AppLocalizations> {
  const _AppLocalizationsDelegate();

  @override
  Future<AppLocalizations> load(Locale locale) {
    return SynchronousFuture<AppLocalizations>(lookupAppLocalizations(locale));
  }

  @override
  bool isSupported(Locale locale) => <String>[
    'bn',
    'en',
    'gu',
    'hi',
    'kn',
    'ml',
    'mr',
    'or',
    'pa',
    'ta',
    'te',
  ].contains(locale.languageCode);

  @override
  bool shouldReload(_AppLocalizationsDelegate old) => false;
}

AppLocalizations lookupAppLocalizations(Locale locale) {
  // Lookup logic when only language code is specified.
  switch (locale.languageCode) {
    case 'bn':
      return AppLocalizationsBn();
    case 'en':
      return AppLocalizationsEn();
    case 'gu':
      return AppLocalizationsGu();
    case 'hi':
      return AppLocalizationsHi();
    case 'kn':
      return AppLocalizationsKn();
    case 'ml':
      return AppLocalizationsMl();
    case 'mr':
      return AppLocalizationsMr();
    case 'or':
      return AppLocalizationsOr();
    case 'pa':
      return AppLocalizationsPa();
    case 'ta':
      return AppLocalizationsTa();
    case 'te':
      return AppLocalizationsTe();
  }

  throw FlutterError(
    'AppLocalizations.delegate failed to load unsupported locale "$locale". This is likely '
    'an issue with the localizations generation tool. Please file an issue '
    'on GitHub with a reproducible sample app and the gen-l10n configuration '
    'that was used.',
  );
}
