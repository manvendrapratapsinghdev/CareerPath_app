# Graph Report - sapp  (2026-12-25)

## Corpus Check
- 599 files · ~3,132,849 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 96 file(s) not represented in the graph (top: .xml 13, (none) 12, .arb 11)

## Summary
- 5848 nodes · 10077 edges · 243 communities (197 shown, 46 thin omitted)
- Extraction: 99% EXTRACTED · 1% INFERRED · 0% AMBIGUOUS · INFERRED: 86 edges (avg confidence: 0.87)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `a5019ef5`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- App Localization Strings
- AI Chat Tab Screen
- json
- export_dataset.py
- Explore, Bookmarks and Search Tabs
- Live Voice Controller
- Institute Catalog Service
- App Startup and Service Wiring
- Institute Ladder and Taxonomy Tests
- Location Import and Institution Groups
- Legacy Institution Type Workflow
- AI Chat Tab Tests
- Career Option Navigation
- Location Service
- Onboarding and Shared Widgets
- Hybrid Search Grounding
- institute_ladder_screen.dart
- Local SQLite Database
- Preference Repositories
- eval_gemini_ablation.py
- Evaluation Set Builders
- Retrieval Evaluation Tests
- Semantic Index and Grounding Tests
- validate_verifications.py
- App Theme
- search_screen_test.dart
- Guided AI Chat Repository
- Suggestions and Student Profile
- NIRF Ranking Imports
- Prompt and Model Tests
- Answer Analysis and Packaging
- HTTP API Client
- Resource Lists and Filters
- Voice Controller Tests
- resource_tiles.dart
- Profile Screen
- package:shared_preferences/shared_preferences.dart
- Gemini Key and Voice Settings
- Home Screen
- AI Provider Config
- argparse
- Feedback, Web View and Analytics
- Gemini Live Client
- Institute Name Cleanup
- Stateful Widgets
- import_verified_institutions.py
- load_family_batch.py
- Career Data Service
- Institute Catalog Model
- Research Paper and Related Work
- AI Chat Models
- Live Voice Tools
- Family Batch Loader Tests
- Analytics Service
- rate_prompt_repository.dart
- Native Audio Bridge
- Linux Runner
- Family Overcount Fixes
- Duplicate Institute Merge
- Android Echo Cancellation (AEC3)
- Multi-Agent Dev Pipeline
- package:sqflite_common_ffi/sqflite_ffi.dart
- Verification Sampling
- Gemini Chat Repository
- AI Guide Extras
- voice_settings_service.dart
- iOS Audio Volume Handling
- Domain Tier Assignment
- Semantic Index Service
- Institute Classification Model
- India State Research Import
- AI Chat Controller
- animated_list_item.dart
- search_aliases.dart
- Android Live Audio Plugin
- Institute Location Filter Sheet
- Search Spelling Correction
- DataSource
- AI Guide Architecture Docs
- Live Voice Prompts and Contract
- Project Proposal and Career Tree
- NGO Model
- Windows App Entry
- discover_nirf_state_inventory.py
- Career Quiz
- Gemini Key Check
- search_screen.dart
- career_institutes_screen.dart
- Fee Model
- sqlite3
- Shimmer Loading
- Windows Window Class
- AI Guardrails and Language
- App Dependencies
- Win32Window
- iOS App and Audio Plugin
- macOS Plugins and Volume Compensation
- career_institutes_test.dart
- load_fee_batch.py
- Fee Validation Tests
- iOS Audio Session
- Career Route Service
- Live Audio Package Config
- Semantic Index Storage
- Windows Flutter Window
- API URLs
- AI Response Parser
- Fee Service
- Cleanup Apply Tests
- Accreditation and Ranking Policy
- Database Platform Selection
- Institute Campus Model
- suggestions_tab_test.dart
- Course and institute flow fix: plan and technical document
- Data Expansion Plan
- Text to Speech
- Leaf Details Model
- Domain Model
- Evaluation Summary
- Location Filter Model
- Speech Recognition
- AEC3 Gradle Transform
- macOS and iOS Runner Tests
- Unreviewed stored-location fallback
- Place Alias Model
- Stream Model
- Career Node Model
- Domain Tier Model
- Institution Family Model
- Course Levels
- Launcher Icon Config
- Institution Taxonomy
- Notebook Tests
- Fee and NGO Schema Tests
- Native Audio Config
- Institute Model
- Place Record Model
- State Region Model
- audit_database.py
- Windows Plugin Registration
- Voice Turn Flow
- Job Sectors and Leaf Details
- re
- nirf_rankings.py
- institute_detail_screen.dart
- Web Manifest
- Institution Group Model
- _
- course_sheet.dart
- network_aware_wrapper_test.dart
- Book Model
- Feedback Model
- Voice Agent + Data Schema Context
- audit
- State research JSON contract
- StatelessWidget
- Store Listings
- institution_type
- NGO Service
- CareerPath Data Statement
- District Region Model
- Institute Domain Tier Model
- link_course_careers.py
- Pubspec Metadata
- Lint Rules
- Echo-Aware Barge-In
- macOS App Delegate
- Localization Delegate
- Dev Dependencies
- Splash Screen Config
- Official-source and authentication policy
- find_personal_contacts
- SQLite Build Hooks
- Play Store Build Script
- Research Skill Interface
- Android Audio Options
- Flutter Asset Config
- Windows Point
- doc_counts
- Android Main Activity
- import_india_website_cross_check.py
- Shared hybrid retrieval (keyword + semantic)
- pubspec.yaml
- batch_01.sh
- batch_02.sh
- batch_03.sh
- batch_04.sh
- batch_05.sh
- batch_06.sh
- batch_07.sh
- batch_08.sh
- batch_09.sh
- batch_10.sh
- Voice path test coverage
- ai_voice_services.dart
- book_catalog_service.dart
- institute_catalog_taxonomy_test.dart
- _
- leaf_coverage.py
- 5. Technical design
- package:flutter/foundation.dart
- institute_verification.dart
- Retrieval ablation results
- Retrieval ablation results
- app_wrapper.dart
- Retrieval ablation results
- Retrieval ablation results
- Retrieval ablation results
- Retrieval ablation results
- _
- add_courses
- local_data_source.dart
- AiChatRepository
- build_inventory
- section_header.dart
- Automatic screens: grounded vs ungrounded answers
- legacy_group_batches/manifest.json
- Grounded retrieval: normalise, keyword, place, semantic
- ImportClassificationsTest
- guided_ai_prompts_test.dart
- 4. UI changes
- CareerPath evaluation kit
- README.md
- Query normalisation: aliases and spelling correction
- Leaf coverage (275 leaf nodes)
- RATING_GUIDE.md

## God Nodes (most connected - your core abstractions)
1. `LiveAudioPlugin` - 47 edges
2. `LiveAudioPlugin` - 47 edges
3. `load()` - 45 edges
4. `audit()` - 31 edges
5. `Voice Agent + Data Schema Context` - 31 edges
6. `BatchError` - 30 edges
7. `_database()` - 30 edges
8. `LocalDatabase` - 28 edges
9. `apply()` - 28 edges
10. `LoadFamilyBatchTest` - 27 edges

## Surprising Connections (you probably didn't know these)
- `Release B: search and AI answers` --references--> `assign_tiers()`  [INFERRED]
  docs/plans/COURSE_FLOW_FIX_PLAN.md → tooling/domain_tiers.py
- `JSON to database correspondence (institutes, institute_courses, course_career_nodes, node_institutes)` --shares_data_with--> `LocalDatabase`  [INFERRED]
  .agents/skills/state-institute-course-research/references/state-json-contract.md → lib/data/local_database.dart
- `Offline-first catalogue with network-assisted chat and voice` --references--> `LocalDatabase`  [EXTRACTED]
  reports/CareerPath_Mobile_Application_Project_Report.pdf → lib/data/local_database.dart
- `5.6 Search and AI Guide` --references--> `institution_type()`  [INFERRED]
  docs/plans/COURSE_FLOW_FIX_PLAN.md → tooling/discover_nirf_state_inventory.py
- `institutes.csv: three checks per row` --references--> `institution_type()`  [INFERRED]
  research/eval/verification/CHECKING_GUIDE.md → tooling/discover_nirf_state_inventory.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Develop, review, QA, commit task loop** — _claude_agents_feature_bottom_up, _claude_agents_review_review_checklist, _claude_agents_qa_qa_gates, _claude_agents_commit_commit_gate [EXTRACTED 1.00]
- **Grounded answer chain: guardrails, retrieval, coverage note** — docs_research_paper_draft_guardrail_order, docs_research_paper_draft_grounded_retrieval_pipeline, docs_research_paper_draft_coverage_aware_answering, docs_research_paper_draft_model_talks_phone_knows [EXTRACTED 1.00]
- **Institution classification axes** — docs_plans_institution_hierarchy_plan_institution_groups, docs_plans_institution_hierarchy_plan_domain_tier_ladder, docs_plans_institution_hierarchy_plan_location_hierarchy [EXTRACTED 1.00]
- **Evaluate, fix, held-out test cycle** — docs_research_evaluation_results_offline_retrieval_eval, docs_research_evaluation_results_place_filter_defect, docs_research_evaluation_results_unreviewed_location_fallback, docs_research_heldout_results_heldout_protocol [EXTRACTED 1.00]
- **State research: discover, verify, package** — _agents_skills_state_institute_course_research_skill_state_inventory, _agents_skills_state_institute_course_research_skill_batch_waves, _agents_skills_state_institute_course_research_references_state_json_contract_handoff_json, _agents_skills_state_institute_course_research_references_source_policy_source_order, _agents_skills_state_institute_course_research_references_source_policy_verified_rules [EXTRACTED 1.00]
- **Voice turn pipeline** — docs_context_voice_agent_context_voice_architecture, docs_context_voice_agent_context_voice_turn_flow, docs_context_voice_agent_context_tool_contract, docs_context_voice_agent_context_hybrid_retrieval [EXTRACTED 1.00]
- **Institution verification and import pipeline** — tooling_college_agent_workflow_isolated_worker_pipeline, tooling_college_agents_worker_prompt_official_source_rule, tooling_college_agent_workflow_gated_atomic_import, tooling_college_agents_worker_prompt_outcome_statuses [INFERRED 0.85]

## Communities (243 total, 46 thin omitted)

### Community 0 - "App Localization Strings"
Cohesion: 0.01
Nodes (359): ai_blockedMessage, ai_blockedTitle, ai_cancel, ai_checkingData, ai_clearChat, ai_copied, ai_copy, ai_errorMessage (+351 more)

### Community 1 - "AI Chat Tab Screen"
Cohesion: 0.02
Nodes (102): analyticsService, _autoReadResponse, build, _buildConversation, _chatController, _clock, _comment, _composerFocus (+94 more)

### Community 2 - "json"
Cohesion: 0.06
Nodes (42): Bounded verification batches (5 by default, max 10, 5 parallel agents), build_prompt(), filesystem_component(), is_government_source(), is_official_url(), is_state_fee_committee_source(), load_career_nodes(), load_inventory_institution() (+34 more)

### Community 3 - "export_dataset.py"
Cohesion: 0.17
Nodes (9): allowed_confidences(), existing_tables(), Export, export_dataset(), render_readme(), sha256_file(), write_table(), ExportDatasetTest (+1 more)

### Community 4 - "Explore, Bookmarks and Search Tabs"
Cohesion: 0.03
Nodes (69): Side-by-side career comparison of 2-3 paths, CareerPathsJsonParser, loadFromAssets, parse, serialize, analyticsService, bookmarkService, BookmarksTab (+61 more)

### Community 5 - "Live Voice Controller"
Cohesion: 0.02
Nodes (79): _afterBargeIn, _announceQuestion, _answerSent, _answerTools, _armIdle, _armTurnTimer, _audio, _bargeInOpen (+71 more)

### Community 6 - "Institute Catalog Service"
Cohesion: 0.02
Nodes (95): accreditations, admitsStudentsOnly, asksForRankings, _byId, byInstitutionType, campuses, CareerInstitute, careerInstitutes (+87 more)

### Community 7 - "App Startup and Service Wiring"
Cohesion: 0.04
Nodes (45): CareerPath Future Plan, System/Light/Dark theme toggle, Exploration progress tracker, Rate-the-app prompt and feedback form, Recently viewed and depth indicator, Share career paths, aiChatRepository, aiGemini (+37 more)

### Community 8 - "Institute Ladder and Taxonomy Tests"
Cohesion: 0.04
Nodes (49): LocalDatabase, local, main, _seed, main, careers, catalog, db (+41 more)

### Community 9 - "Location Import and Institution Groups"
Cohesion: 0.15
Nodes (18): _canonical_city(), display_name(), _field(), import_lgd_master(), _insert_campus(), _insert_place(), LgdDistrict, LgdState (+10 more)

### Community 10 - "Legacy Institution Type Workflow"
Cohesion: 0.06
Nodes (53): belongs_to_website(), build_inventory(), collect_batch(), ensure_type_columns(), is_http_url(), load_inventory(), load_json(), load_or_create_state() (+45 more)

### Community 11 - "AI Chat Tab Tests"
Cohesion: 0.03
Nodes (54): available, _buildApp, cancel, cancelCount, close, complete, connect, controller (+46 more)

### Community 12 - "Career Option Navigation"
Cohesion: 0.03
Nodes (59): _navigateToNode, _startComparison, build, build, _navigateToEditProfile, _openAiSource, _openInstitute, _showAll (+51 more)

### Community 13 - "Location Service"
Cohesion: 0.03
Nodes (61): _abbreviations, _addDistrictKey, _addPlaceKey, _cities, citiesIn, _City, cityAliases, cityKeys (+53 more)

### Community 14 - "Onboarding and Shared Widgets"
Cohesion: 0.03
Nodes (65): Three-screen onboarding tour, build, _buildPage, color, _controller, createState, _currentPage, description (+57 more)

### Community 15 - "Hybrid Search Grounding"
Cohesion: 0.06
Nodes (29): AiGroundingContext, _aliases, _aliasTable, books, _buildSpelling, _capInstituteSources, _careerDataService, _careerIntentWords (+21 more)

### Community 16 - "institute_ladder_screen.dart"
Cohesion: 0.04
Nodes (48): Catalog, location and route services, Shared place resolver and cascading filter, build, _buildEmpty, _buildFilters, _buildLadder, _buildSteps, catalog (+40 more)

### Community 17 - "Local SQLite Database"
Cohesion: 0.03
Nodes (49): _assetPath, _buildChildMap, _careerInstitutesSql, _classifiedInstitutes, close, _db, _dbFileName, getAllNodes (+41 more)

### Community 18 - "Preference Repositories"
Cohesion: 0.05
Nodes (36): Bookmarks / saved career paths, Offline access for saved paths via cached leaf details, add, BookmarkRepository, getAll, isBookmarked, _key, _prefs (+28 more)

### Community 19 - "eval_gemini_ablation.py"
Cohesion: 0.05
Nodes (25): Grounded vs ungrounded answer screen (366 answers), build_prompt(), Client, DryRunClient, GeminiClient, load_questions(), main(), make_sheet() (+17 more)

### Community 20 - "Evaluation Set Builders"
Cohesion: 0.06
Nodes (26): build(), city_ids(), connect_readonly(), leaf_nodes(), main(), nodes_named(), norm_city(), perturb() (+18 more)

### Community 21 - "Retrieval Evaluation Tests"
Cohesion: 0.05
Nodes (33): aliases, _bareId, _block, byVariant, _fixed, gold, goldAny, _guardrailRows (+25 more)

### Community 22 - "Semantic Index and Grounding Tests"
Cohesion: 0.03
Nodes (64): GeminiKeyException, main, parser, main, parser, main, _careers, getKey (+56 more)

### Community 23 - "validate_verifications.py"
Cohesion: 0.08
Nodes (20): State Institute Course Research Skill, Resumable state candidate inventory, State-agnostic college verification pipeline, curated_record(), main(), parse_args(), State College Verification Agents Workflow, State inventory contract (institutions array) (+12 more)

### Community 24 - "App Theme"
Cohesion: 0.04
Nodes (44): accentPalette, AppColors, AppRadius, AppShadows, AppSpacing, AppTheme, art, base (+36 more)

### Community 25 - "search_screen_test.dart"
Cohesion: 0.06
Nodes (23): Choice, InstituteListingCard, blockWrites, folder, main, path, catalog, db (+15 more)

### Community 26 - "Guided AI Chat Repository"
Cohesion: 0.05
Nodes (38): _allowRequest, _appHelp, blockedAnswer, _cache, _cacheTtl, _chatBlocked, _client, _clip (+30 more)

### Community 27 - "Suggestions and Student Profile"
Cohesion: 0.04
Nodes (47): hasProfile, _keyName, _keyStream, loadProfile, _prefs, ProfileRepository, saveProfile, analyticsService (+39 more)

### Community 28 - "NIRF Ranking Imports"
Cohesion: 0.32
Nodes (10): direct_cells(), direct_rows(), fetch_html(), first_cell_text(), main(), NirfEntry, parse_args(), parse_participants() (+2 more)

### Community 29 - "Prompt and Model Tests"
Cohesion: 0.04
Nodes (18): main, main, main, main, main, main, main, main (+10 more)

### Community 30 - "Answer Analysis and Packaging"
Cohesion: 0.11
Nodes (12): database_user_version(), load_json(), main(), parse_args(), sha256_file(), analyse(), database_names(), load() (+4 more)

### Community 31 - "HTTP API Client"
Cohesion: 0.07
Nodes (26): ApiException, _cache, _CacheEntry, cacheTtl, clearCache, _client, _createClient, data (+18 more)

### Community 32 - "Resource Lists and Filters"
Cohesion: 0.05
Nodes (38): _apply, build, _clear, count, createState, dispose, id, initialSelection (+30 more)

### Community 33 - "Voice Controller Tests"
Cohesion: 0.06
Nodes (33): live_audio native audio plugin, VoiceAssistantAudioBridge, audioSent, close, connect, data, emit, _events (+25 more)

### Community 34 - "resource_tiles.dart"
Cohesion: 0.10
Nodes (15): book, BookTile, build, child, color, icon, institute, InstituteTile (+7 more)

### Community 35 - "Profile Screen"
Cohesion: 0.05
Nodes (35): name, ProfileData, stream, analyticsService, _animController, build, _buildActions, _buildFooter (+27 more)

### Community 36 - "package:shared_preferences/shared_preferences.dart"
Cohesion: 0.04
Nodes (44): ExplorationRepository, addVisit, clear, getAll, _key, maxItems, _prefs, RecentlyViewedRepository (+36 more)

### Community 37 - "Gemini Key and Voice Settings"
Cohesion: 0.06
Nodes (30): AiGeminiJson, _client, generate, _keyService, createAiHttpClient, _apiKey, clear, _client (+22 more)

### Community 38 - "Home Screen"
Cohesion: 0.05
Nodes (31): aiChatRepository, aiGuideExtras, _aiGuideTab, aiVoiceServices, analyticsService, bookmarkService, careerDataService, _checkRatePrompt (+23 more)

### Community 39 - "AI Provider Config"
Cohesion: 0.05
Nodes (39): defaultVoice, embeddingBatchPause, embeddingBatchSize, embeddingDimensions, embeddingModel, generationTimeout, keyTimeout, liveBargeInConfirmFrames (+31 more)

### Community 40 - "argparse"
Cohesion: 0.07
Nodes (20): Verified data problems D1-D11, build(), cell(), main(), notebook(), backfill(), load_types(), main() (+12 more)

### Community 41 - "Feedback, Web View and Analytics"
Cohesion: 0.05
Nodes (30): Reviewer notes: no login, preferences stored locally, anonymous Firebase Analytics, no PII to server, Firebase Analytics event tracking, analyticsService, build, _buildCategorySelector, _buildStarRating, _category, _categoryLabel (+22 more)

### Community 42 - "Gemini Live Client"
Cohesion: 0.07
Nodes (35): args, calls, close, code, connect, _events, GeminiLiveClient, id (+27 more)

### Community 43 - "Institute Name Cleanup"
Cohesion: 0.09
Nodes (34): abbreviation(), apply(), base_key(), city_key(), CleanupError, _cluster(), compact(), _department_parts() (+26 more)

### Community 44 - "Stateful Widgets"
Cohesion: 0.07
Nodes (37): Source chips open Explore; bookmarks in Saved tab; new chat clears conversation, AiChatTab, _AiChatTabState, _ChatComposer, _ChatComposerState, _FeedbackSheet, _FeedbackSheetState, _VoiceOrb (+29 more)

### Community 45 - "import_verified_institutions.py"
Cohesion: 0.07
Nodes (22): fill_states(), fix_spellings(), fix_text(), _keep_case(), main(), ensure_columns(), ensure_course_columns(), ensure_schema() (+14 more)

### Community 46 - "load_family_batch.py"
Cohesion: 0.05
Nodes (32): Offline DB build and family batch pipeline, hide(), main(), add_accreditations(), add_campuses(), BatchError, campus_place(), classify() (+24 more)

### Community 47 - "Career Data Service"
Cohesion: 0.05
Nodes (35): Client-side debounced search (300ms, 50-result cap), _api, _booksMap, _depthDfs, _eagerLoadAllNodes, ensureInitialized, _fallbackStreams, fetchChildrenOf (+27 more)

### Community 48 - "Institute Catalog Model"
Cohesion: 0.05
Nodes (34): accreditations, campuses, careerSlugs, categories, category, classification, courses, credential (+26 more)

### Community 49 - "Research Paper and Related Work"
Cohesion: 0.07
Nodes (15): Offline Evaluation Results (development set), Held-out Evaluation Results, Held-out hit rate 0.844 vs 0.968 development, Paper Draft (superseded), AiGuardrails, _stopWords, _coverageNote, searchFillerWords (+7 more)

### Community 50 - "AI Chat Models"
Cohesion: 0.06
Nodes (32): AiAnswerSection, AiChatMessage, AiChatRequest, AiChatRole, AiChatStatus, answer, body, chatBlocked (+24 more)

### Community 51 - "Live Voice Tools"
Cohesion: 0.06
Nodes (30): directAnswer, execute, extraGrounding, _format, grounding, intent, isFollowUp, language (+22 more)

### Community 52 - "Family Batch Loader Tests"
Cohesion: 0.15
Nodes (4): Claims, load(), _database(), LoadFamilyBatchTest

### Community 53 - "Analytics Service"
Cohesion: 0.06
Nodes (30): _analytics, _enabled, _log, logBookmarkAdded, logBookmarkRemoved, logBookTapped, logCategoryTapped, logCompareOpened (+22 more)

### Community 54 - "rate_prompt_repository.dart"
Cohesion: 0.08
Nodes (22): Local storage keys and semantic index files, _dontAskAgainKey, _firstSessionDateKey, getDontAskAgain, getFirstSessionDate, getSessionCount, incrementSessionCount, _prefs (+14 more)

### Community 55 - "Native Audio Bridge"
Cohesion: 0.06
Nodes (30): bytes, _captureRemainder, _channel, dispose, drainPlayer, _interruptions, isPlaying, level (+22 more)

### Community 56 - "Linux Runner"
Cohesion: 0.08
Nodes (14): fl_register_plugins(), main(), first_frame_cb(), my_application_activate(), my_application_class_init(), my_application_dispose(), my_application_init(), my_application_local_command_line() (+6 more)

### Community 57 - "Family Overcount Fixes"
Cohesion: 0.15
Nodes (5): _append_note(), apply(), _classification(), _name(), FixFamilyOvercountsTest

### Community 58 - "Duplicate Institute Merge"
Cohesion: 0.10
Nodes (6): near_matches(), key(), apply(), MergeDuplicateInstitutesTest, over(), ReimportedInstitutesTest

### Community 60 - "Multi-Agent Dev Pipeline"
Cohesion: 0.11
Nodes (23): Commit Agent prompt, Gated conventional commit; stage named files only, no secrets, no amend, Feature Development Agent prompt, Bottom-up implementation: models, data, services, screens, QA Agent prompt, Five QA gates: analyze, tests, acceptance criteria, edge cases, integration, Refactoring Agent prompt, Refactoring is structure-only, never changes behaviour (+15 more)

### Community 61 - "package:sqflite_common_ffi/sqflite_ffi.dart"
Cohesion: 0.07
Nodes (20): main, _seed, database, local, main, _schema, _seed, _fee (+12 more)

### Community 62 - "Verification Sampling"
Cohesion: 0.24
Nodes (9): SampleTests, connect_readonly(), course_rows(), institute_rows(), link_rows(), main(), sample(), score() (+1 more)

### Community 63 - "Gemini Chat Repository"
Cohesion: 0.09
Nodes (20): blockedAnswer, _buildGeminiRequest, _buildGroundingQuery, _chatBlocked, _client, _contextReferencePattern, dispose, _groundingService (+12 more)

### Community 64 - "AI Guide Extras"
Cohesion: 0.07
Nodes (24): AiDeepDive, AiDeepDiveService, AiGuideExtras, _cache, _careers, _catalog, _dateKey, _day (+16 more)

### Community 65 - "voice_settings_service.dart"
Cohesion: 0.14
Nodes (13): Voice conversation: Talk button, barge-in (switchable), voice choice with preview, spoken answers toggle, Voice settings and voice preview, VoicePreviewService, interruptions, _interruptionsKey, _prefs, setInterruptions, setSpokenAnswers (+5 more)

### Community 67 - "Domain Tier Assignment"
Cohesion: 0.10
Nodes (16): assign_tiers(), ladder(), main(), parse_args(), seed(), tier_for(), tier_rows(), main() (+8 more)

### Community 68 - "Semantic Index Service"
Cohesion: 0.08
Nodes (23): AiChatSource, batchPause, build, _building, catalog, _client, dispose, _embed (+15 more)

### Community 69 - "Institute Classification Model"
Cohesion: 0.07
Nodes (26): admitsStudents, confidence, familySlug, fromJson, groupCode, instituteId, isChild, isFamilyRecord (+18 more)

### Community 70 - "India State Research Import"
Cohesion: 0.12
Nodes (26): add_campuses(), address_page(), official_district(), add_campus_location(), canonical_state(), clean_name(), clean_text(), ensure_research_tables() (+18 more)

### Community 71 - "AI Chat Controller"
Cohesion: 0.08
Nodes (21): addLocalExchange, AiChatLoadState, _boundedHistory, _chatBlocked, _dataVersion, _generation, hasMessages, isSending (+13 more)

### Community 72 - "animated_list_item.dart"
Cohesion: 0.11
Nodes (14): AnimatedListItem, _AnimatedListItemState, build, child, _controller, createState, delay, dispose (+6 more)

### Community 73 - "search_aliases.dart"
Cohesion: 0.22
Nodes (5): _aliases, asset, keyWords, _longestKey, parse

### Community 75 - "Institute Location Filter Sheet"
Cohesion: 0.07
Nodes (24): _apply, build, choice, createState, _districtLgd, ensureLoaded, initial, initState (+16 more)

### Community 76 - "Search Spelling Correction"
Cohesion: 0.10
Nodes (20): _better, _byLength, _closest, _commonWords, correct, _dictionary, dictionaryAsset, distance (+12 more)

### Community 77 - "DataSource"
Cohesion: 0.15
Nodes (14): VOICE_AGENT_CONTEXT session map must be updated with voice, search, schema or prefs changes, Bootstrapping and offline-first data layer, Offline-first bundled SQLite DB behind DataSource abstraction, LocalDataSource, main, ApiClient, DataSource, getNodeChildren (+6 more)

### Community 78 - "AI Guide Architecture Docs"
Cohesion: 0.12
Nodes (12): AI Guide direct Gemini architecture, Typed chat runtime flow, AI Guide Product and Technical Requirements, Prototype limitations and production path, AiProviderConfig, AiChatController, AiChatRepository, GeminiAiChatRepository (+4 more)

### Community 79 - "Live Voice Prompts and Contract"
Cohesion: 0.09
Nodes (24): Voice tool contract: route_query, search_careers, format_answer, _, advice, all, appHelp, career, clarification, echoIgnored (+16 more)

### Community 80 - "Project Proposal and Career Tree"
Cohesion: 0.10
Nodes (22): AI Guide voice conversation on Gemini Live (in progress), Not started: admin panel, recommender, analytics dashboard, NLP query mapping, F1-F4, BreadcrumbEntry, label, nodeId, CareerNode, SemanticIndexService, CareerPath Project Proposal (MTP) (+14 more)

### Community 81 - "NGO Model"
Cohesion: 0.08
Nodes (23): amountInr, applicationUrl, benefit, confidence, deadlineText, description, educationLevel, eligibility (+15 more)

### Community 82 - "Windows App Entry"
Cohesion: 0.13
Nodes (4): wWinMain(), CreateAndAttachConsole(), GetCommandLineArguments(), Utf8FromUtf16()

### Community 83 - "discover_nirf_state_inventory.py"
Cohesion: 0.31
Nodes (5): discover(), fetch_participants(), identity_key(), main(), parse_args()

### Community 84 - "Career Quiz"
Cohesion: 0.09
Nodes (21): Career quiz: 8 questions weighted over 14 categories, analyticsService, build, _buildQuestion, _buildResults, _careerMap, createState, _currentIndex (+13 more)

### Community 85 - "Gemini Key Check"
Cohesion: 0.13
Nodes (10): call(), flash_models(), main(), read_key(), try_model(), FakeResponse, KeyCheckTests, opener_failing() (+2 more)

### Community 86 - "search_screen.dart"
Cohesion: 0.06
Nodes (26): _aliases, analyticsService, bookmarkService, build, _buildBody, _careerCard, careerDataService, _controller (+18 more)

### Community 87 - "career_institutes_screen.dart"
Cohesion: 0.07
Nodes (23): build, _buildFilters, _buildList, careerName, catalog, _chooseState, _clearFilters, createState (+15 more)

### Community 88 - "Fee Model"
Cohesion: 0.09
Nodes (21): academicYear, amountInr, amountLabel, category, confidence, courseId, digits, feeType (+13 more)

### Community 89 - "sqlite3"
Cohesion: 0.06
Nodes (13): Bundled career_path.db snapshot, main(), parse_args(), apply(), main(), parse_args(), Attach, main() (+5 more)

### Community 90 - "Shimmer Loading"
Cohesion: 0.10
Nodes (19): _animation, borderRadius, build, child, _controller, createState, dispose, height (+11 more)

### Community 91 - "Windows Window Class"
Cohesion: 0.12
Nodes (9): EnableFullDpiSupportIfAvailable(), EnableNonClientDpiScaling, Scale(), Win32Window::Win32Window(), WindowClassRegistrar, class_registered_, WindowClassRegistrar::GetWindowClass(), instance_ (+1 more)

### Community 92 - "AI Guardrails and Language"
Cohesion: 0.18
Nodes (11): _, AiLanguage, _anyLetter, detect, _devanagari, _hinglishWords, instruction, _latin (+3 more)

### Community 93 - "App Dependencies"
Cohesion: 0.10
Nodes (21): dependencies, connectivity_plus, firebase_analytics, firebase_core, flutter_localizations, flutter_native_splash, flutter_tts, http (+13 more)

### Community 94 - "Win32Window"
Cohesion: 0.16
Nodes (7): Size, height, width, Win32Window, child_content_, quit_on_close_, window_handle_

### Community 95 - "iOS App and Audio Plugin"
Cohesion: 0.11
Nodes (9): AVFoundation, Flutter, AppDelegate, VoiceError, audioFormat, .errorDescription, inputUnavailable, invalidBytes (+1 more)

### Community 96 - "macOS Plugins and Volume Compensation"
Cohesion: 0.11
Nodes (13): connectivity_plus, firebase_analytics, firebase_core, flutter_tts, Foundation, RegisterGeneratedPlugins(), OutputVolumeCompensation, share_plus (+5 more)

### Community 97 - "career_institutes_test.dart"
Cohesion: 0.14
Nodes (8): cache, main, testDetails, catalog, db, details, main, _seed

### Community 98 - "load_fee_batch.py"
Cohesion: 0.16
Nodes (7): BatchError, load_batch(), load_file(), _split_extras(), validate_file(), verification_rows(), LoadFeeBatchTest

### Community 99 - "Fee Validation Tests"
Cohesion: 0.16
Nodes (3): FeeSchemaTest, ValidateFeesTest, _validator()

### Community 102 - "Career Route Service"
Cohesion: 0.11
Nodes (14): CareerRoute, _db, domain, entryExams, hasCollegeLadder, mixed, parse, routeForDomain (+6 more)

### Community 103 - "Live Audio Package Config"
Cohesion: 0.11
Nodes (18): package, pluginClass, dependencies, flutter, description, environment, flutter, sdk (+10 more)

### Community 104 - "Semantic Index Storage"
Cohesion: 0.11
Nodes (10): create, data, dir, floats, ids, meta, saveSemanticIndex, saveSemanticIndex (+2 more)

### Community 105 - "Windows Flutter Window"
Cohesion: 0.12
Nodes (4): FlutterWindow, flutter_controller_, FlutterWindow::FlutterWindow(), project_

### Community 106 - "API URLs"
Cohesion: 0.11
Nodes (15): baseUrl, books, _geminiBaseUrl, geminiBatchEmbed, geminiGenerateContent, geminiKeyConfig, geminiLiveWebSocket, institutes (+7 more)

### Community 107 - "AI Response Parser"
Cohesion: 0.11
Nodes (18): _, answeredQuestions, answers, _blockHeading, _clean, _inlineHeading, isEmpty, _isGeneric (+10 more)

### Community 108 - "Fee Service"
Cohesion: 0.12
Nodes (14): academicYear, courseCount, _db, feesForCourse, FeeSummary, instituteFees, label, max (+6 more)

### Community 109 - "Cleanup Apply Tests"
Cohesion: 0.15
Nodes (6): ApplyTest, _approved(), _by_source(), CommandLineTest, _database(), ProposeTest

### Community 110 - "Accreditation and Ranking Policy"
Cohesion: 0.12
Nodes (14): getDisplayRanking, nirfCategoriesFor, body, fromJson, grade, InstituteAccreditation, instituteId, isInstitutionLevel (+6 more)

### Community 111 - "Database Platform Selection"
Cohesion: 0.07
Nodes (19): bytes, data, dbDir, dbPath, installDatabase, next, openBundledDatabase, openDatabase (+11 more)

### Community 112 - "Institute Campus Model"
Cohesion: 0.12
Nodes (16): districtLgd, districtName, fromJson, id, InstituteCampus, instituteId, isMain, name (+8 more)

### Community 113 - "suggestions_tab_test.dart"
Cohesion: 0.08
Nodes (15): _buildFeedbackButton, buildApp, buildHomeFlowApp, main, profileService, buildScreen, institutes, main (+7 more)

### Community 114 - "Course and institute flow fix: plan and technical document"
Cohesion: 0.11
Nodes (17): 10. Not in this plan, 1. Summary, 2.1 What the imports changed, 2.2 Root causes, 2.3 Check results today, 2. Evidence, 3. Target flow, 6. Order that must not change (+9 more)

### Community 115 - "Data Expansion Plan"
Cohesion: 0.23
Nodes (13): Fees and NGO code, not yet in shipped asset, Data expansion plan: colleges, fees, NGOs, scholarships, dataset, App support for fees and NGOs, Course, duration and eligibility gap, Database audit as expansion gate, Versioned exportable CSV/JSON dataset, Fee schema (course_fees, institute_fees), CourseFee (+5 more)

### Community 116 - "Text to Speech"
Cohesion: 0.11
Nodes (11): AiChatResponse, DeviceTextToSpeechService, dispose, _flutterTts, setHandlers, speak, stop, TextToSpeechService (+3 more)

### Community 117 - "Leaf Details Model"
Cohesion: 0.09
Nodes (18): book, BookRecord, fromJson, nodeIds, nodeNames, toJson, books, fromJson (+10 more)

### Community 118 - "Domain Model"
Cohesion: 0.13
Nodes (14): entranceExamList, entranceExams, fromJson, hasCollegeLadder, name, nirfCategoriesByDomain, nirfFallbackCategories, regulatorList (+6 more)

### Community 120 - "Evaluation Summary"
Cohesion: 0.21
Nodes (5): failure_breakdown(), main(), render(), table(), SummariseTests

### Community 121 - "Location Filter Model"
Cohesion: 0.14
Nodes (13): decode, districtLgd, districtName, encode, fromJson, InstituteLocationFilter, isAllIndia, onlineOnly (+5 more)

### Community 122 - "Speech Recognition"
Cohesion: 0.11
Nodes (11): cancel, DeviceSpeechRecognitionService, dispose, initialize, SpeechRecognitionService, SpeechResultCallback, _speechToText, startListening (+3 more)

### Community 124 - "macOS and iOS Runner Tests"
Cohesion: 0.18
Nodes (6): Cocoa, FlutterMacOS, RunnerTests, MainFlutterWindow, RunnerTests, XCTest

### Community 125 - "Unreviewed stored-location fallback"
Cohesion: 0.40
Nodes (4): describe, find, matchesStoredText, ResolvedPlace

### Community 126 - "Place Alias Model"
Cohesion: 0.15
Nodes (10): alias, districtLgd, fromJson, PlaceAlias, placeId, stateCode, toJson, build (+2 more)

### Community 127 - "Stream Model"
Cohesion: 0.15
Nodes (11): categoryIds, fromJson, hashCode, id, intro, _listEquals, name, operator (+3 more)

### Community 128 - "Career Node Model"
Cohesion: 0.15
Nodes (12): childCount, childIds, fromJson, hashCode, id, intro, isLeaf, _listEquals (+4 more)

### Community 129 - "Domain Tier Model"
Cohesion: 0.15
Nodes (12): domainSlug, entryExams, familySlugList, familySlugs, fromJson, groupCodeList, groupCodes, isApex (+4 more)

### Community 130 - "Institution Family Model"
Cohesion: 0.15
Nodes (11): fromJson, groupCode, name, nationalCount, nationalCountAsOf, officialListUrl, regulatorList, regulators (+3 more)

### Community 131 - "Course Levels"
Cohesion: 0.14
Nodes (14): _, certificate, _certificateWords, diploma, doctoral, integrated, isLevelWord, _levelWords (+6 more)

### Community 132 - "Launcher Icon Config"
Cohesion: 0.15
Nodes (13): flutter_launcher_icons, android, image_path, ios, macos, web, windows, generate (+5 more)

### Community 133 - "Institution Taxonomy"
Cohesion: 0.17
Nodes (5): apply(), main(), parse_args(), _database(), InstitutionTaxonomyTest

### Community 135 - "Fee and NGO Schema Tests"
Cohesion: 0.32
Nodes (3): _database(), FeesNgosSchemaTest, _insert()

### Community 136 - "Native Audio Config"
Cohesion: 0.17
Nodes (10): androidSoftwareAec3Enabled, correctedAecDelayActiveEnabled, correctedAecDelayShadowEnabled, echoDiagnosticsEnabled, iosOutputVolumeCompensationEnabled, iosPlaybackDrainDelay, NativeAudioProcessingConfig, noiseSuppressionEnabled (+2 more)

### Community 137 - "Institute Model"
Cohesion: 0.15
Nodes (12): city, courseIds, description, district, fromJson, id, institutionType, name (+4 more)

### Community 138 - "Place Record Model"
Cohesion: 0.17
Nodes (11): districtLgd, districtName, fromJson, id, isDistrictHeadquarters, kind, name, PlaceRecord (+3 more)

### Community 139 - "State Region Model"
Cohesion: 0.17
Nodes (11): code, countryCode, fromJson, isUnionTerritory, kind, lgdCode, name, StateRegion (+3 more)

### Community 140 - "audit_database.py"
Cohesion: 0.28
Nodes (18): ancestors(), check_app_impact(), check_coverage(), check_fees_ngos(), check_integrity(), check_quality(), check_shipped_file(), check_structure() (+10 more)

### Community 142 - "Voice Turn Flow"
Cohesion: 0.13
Nodes (13): Student safety guardrails, Voice turn flow (route_query, format_answer), addVoiceAnswer, addVoiceQuestion, _discardHeldSpeech, _finishTurn, LiveVoiceController, _releaseHeldSpeech (+5 more)

### Community 143 - "Job Sectors and Leaf Details"
Cohesion: 0.18
Nodes (10): Book, Institute, description, fromJson, id, JobSector, name, toString (+2 more)

### Community 144 - "re"
Cohesion: 0.20
Nodes (11): main(), add(), everyday(), norm(), spells(), match(), words(), match() (+3 more)

### Community 145 - "nirf_rankings.py"
Cohesion: 0.20
Nodes (7): clean_name(), fetch(), _number(), parse_page(), _rows(), snapshot(), NirfRankingsTest

### Community 146 - "institute_detail_screen.dart"
Cohesion: 0.08
Nodes (19): Flutter college ladder, filters and grounding changes, build, _buildPage, careerCourses, careerName, catalog, createState, dispose (+11 more)

### Community 147 - "Web Manifest"
Cohesion: 0.18
Nodes (10): background_color, description, display, icons, name, orientation, prefer_related_applications, short_name (+2 more)

### Community 148 - "Institution Group Model"
Cohesion: 0.20
Nodes (8): admitsStudents, code, description, fromJson, name, sortOrder, toJson, toString

### Community 150 - "_"
Cohesion: 0.09
Nodes (22): _, _campus, CourseDisplay, CourseDuration, CourseLevelGroup, CourseMode, duration, eligibility (+14 more)

### Community 151 - "course_sheet.dart"
Cohesion: 0.11
Nodes (18): InstituteCourse, build, course, courseLevelLabel, _CourseSheet, _CourseSheetState, CourseTile, createState (+10 more)

### Community 152 - "network_aware_wrapper_test.dart"
Cohesion: 0.09
Nodes (18): _connectivity, _isConnected, NetworkService, onConnectivityChanged, async, banner, build, changes (+10 more)

### Community 153 - "Book Model"
Cohesion: 0.22
Nodes (8): author, description, fromJson, id, title, toJson, toString, url

### Community 154 - "Feedback Model"
Cohesion: 0.22
Nodes (8): category, FeedbackCategory, FeedbackData, fromJson, label, message, rating, toJson

### Community 155 - "Voice Agent + Data Schema Context"
Cohesion: 0.12
Nodes (21): Voice Agent + Data Schema Context, career_path.db SQLite schema, Reconnect, replay and timeout handling, Measured retrieval gap in place filtering, Institution taxonomy and domain-tier tables, Institution Groups and College Hierarchy Plan, Missing career-tree domains, Classification and tier schema (+13 more)

### Community 156 - "audit"
Cohesion: 0.14
Nodes (5): audit(), redact(), sha256(), AuditTests, FeeNgoAuditTests

### Community 157 - "State research JSON contract"
Cohesion: 0.36
Nodes (8): State research JSON contract, JSON to database correspondence (institutes, institute_courses, course_career_nodes, node_institutes), Fee rows preserved: packaged database had no fee tables at contract time, Per-state research handoff JSON (metadata + institutions, database_imported=false), Outcome statuses: verified, manual_review, remove_candidate, pending, CareerPath Database Explorer (database-viewer.html), Read-only in-browser SQLite viewer using sql.js from CDN, Stats and browsing over institutes, institute_courses and career_nodes, with schema and foreign keys

### Community 158 - "StatelessWidget"
Cohesion: 0.11
Nodes (18): CareerPathApp, _OnboardingWrapper, _AnswerSections, _BlockedNotice, _ChatEmptyState, _ChatErrorCard, _ChatHeader, _MessageBubble (+10 more)

### Community 159 - "Store Listings"
Cohesion: 0.32
Nodes (7): App store listing information, Store pitch: complete structured career map with affordability focus and bookmarks, Google Play and Apple App Store listing draft, Pre-launch checklist with contact, support and policy URL placeholders, Draft privacy statement claims no analytics or data-collecting SDKs, Required graphics, screenshot order and locales (hi-IN, en-IN, en-US), Offline-first store description for Play and App Store, rated Everyone / 4+

### Community 160 - "institution_type"
Cohesion: 0.18
Nodes (9): courses.csv: two checks per row, institutes.csv: three checks per row, links.csv: one check per row, Manual checking guide, Saving, Scoring (after you finish), The three words, institution_type() (+1 more)

### Community 161 - "NGO Service"
Cohesion: 0.25
Nodes (5): _db, ngos, programmesForNgo, programmesForNode, scholarshipsForNode

### Community 162 - "CareerPath Data Statement"
Cohesion: 0.08
Nodes (20): CareerPath Privacy Policy, Anonymous aggregated Firebase Analytics, Users may be under 18; no knowing collection from under-13s, Profile, history, bookmarks and settings stored only on device, No third-party sharing, advertising or tracking; only internet permission stated, CareerPath Data Statement, Paper Guide: project to paper, Candidate venues (COMPASS, CODS, SPELLL, MMLow) (+12 more)

### Community 163 - "District Region Model"
Cohesion: 0.25
Nodes (7): DistrictRegion, fromJson, lgdCode, name, stateCode, toJson, toString

### Community 164 - "Institute Domain Tier Model"
Cohesion: 0.25
Nodes (7): domainSlug, fromJson, InstituteDomainTier, instituteId, tier, toJson, toString

### Community 165 - "link_course_careers.py"
Cohesion: 0.23
Nodes (3): link(), main(), LinkCourseCareersTest

### Community 166 - "Pubspec Metadata"
Cohesion: 0.29
Nodes (6): description, environment, sdk, name, publish_to, version

### Community 167 - "Lint Rules"
Cohesion: 0.33
Nodes (5): analyzer, exclude, include, linter, rules

### Community 168 - "Echo-Aware Barge-In"
Cohesion: 0.40
Nodes (4): _gate, _interruptLocally, isOwnEcho, isStudentSpeech

### Community 171 - "Localization Delegate"
Cohesion: 0.40
Nodes (5): App localization in 10 Indian languages, AppLocalizations, _AppLocalizationsDelegate, of, Regional language support

### Community 172 - "Dev Dependencies"
Cohesion: 0.33
Nodes (6): dev_dependencies, flutter_launcher_icons, flutter_lints, flutter_test, sqflite_common_ffi, sdk

### Community 173 - "Splash Screen Config"
Cohesion: 0.33
Nodes (6): flutter_native_splash, android, color, image, ios, web

### Community 175 - "find_personal_contacts"
Cohesion: 0.17
Nodes (7): find_personal_contacts(), _is_amount_range(), main(), md_table(), personal_contact_kind(), render_report(), sorted_findings()

### Community 176 - "SQLite Build Hooks"
Cohesion: 0.40
Nodes (5): hooks, user_defines, name_android, source, sqlite3

### Community 177 - "Play Store Build Script"
Cohesion: 0.60
Nodes (3): fail(), build_play_store.sh script, usage()

### Community 178 - "Research Skill Interface"
Cohesion: 0.50
Nodes (3): interface, display_name, short_description

### Community 180 - "Flutter Asset Config"
Cohesion: 0.50
Nodes (4): flutter, assets, generate, uses-material-design

### Community 181 - "Windows Point"
Cohesion: 0.50
Nodes (3): Point, x, y

### Community 182 - "doc_counts"
Cohesion: 0.18
Nodes (4): doc_counts(), normalise(), variant_key(), HelperTests

### Community 185 - "import_india_website_cross_check.py"
Cohesion: 0.31
Nodes (6): main(), nullable_bool(), nullable_int(), nullable_text(), parse_args(), read_csv()

### Community 186 - "Shared hybrid retrieval (keyword + semantic)"
Cohesion: 0.20
Nodes (8): Shared hybrid retrieval (keyword + semantic), BookCatalogService, getLeafDetails, CourseLevels, idsInPlace, _retrieve, merge, retrieve

### Community 208 - "Voice path test coverage"
Cohesion: 0.20
Nodes (7): Voice path test coverage, main, main, main, main, main, main

### Community 209 - "ai_voice_services.dart"
Cohesion: 0.11
Nodes (12): AI Guide in-app help, Chats stay on device; question and matching records are sent to Gemini, _appHelpAsset, createController, extraGrounding, grounding, keyService, preview (+4 more)

### Community 210 - "book_catalog_service.dart"
Cohesion: 0.11
Nodes (15): asksForBooks, _bookWords, _clip, describe, ensureLoaded, _hasWord, _haystack, _loading (+7 more)

### Community 211 - "institute_catalog_taxonomy_test.dart"
Cohesion: 0.10
Nodes (10): main, main, _course, main, catalog, _ids, local, main (+2 more)

### Community 212 - "_"
Cohesion: 0.20
Nodes (9): _, _abusivePattern, isAbusive, isPromptInjection, needsSafetySupport, promptInjectionAnswer, _promptInjectionPattern, safetySupportAnswer (+1 more)

### Community 213 - "leaf_coverage.py"
Cohesion: 0.24
Nodes (7): connect_readonly(), leaf_ids(), main(), report(), resource_sets(), LeafCoverageTests, tiny_database()

### Community 214 - "5. Technical design"
Cohesion: 0.25
Nodes (9): 5.1 One rule for "institutes of this career", 5.2 Code contracts, 5.3 Course display rules, 5.4 Location, 5.5 Refresh, 5.6 Search and AI Guide, 5.7 Database file and startup, 5. Technical design (+1 more)

### Community 215 - "package:flutter/foundation.dart"
Cohesion: 0.14
Nodes (9): _, AiHttpClientFactory, create, _debugCaAsset, _trustDebugCa, addVisit, clear, recentIds (+1 more)

### Community 216 - "institute_verification.dart"
Cohesion: 0.14
Nodes (12): authority, fromJson, instituteId, InstituteVerification, listAsOf, listName, listUrl, referenceId (+4 more)

### Community 217 - "Retrieval ablation results"
Cohesion: 0.22
Nodes (8): Guardrails (regex checks shared by typed chat and voice), Hit rate by category, Hit rate by query style, Out-of-scope (fees, cut-offs, salaries), Overall, Place correctness (cited institutes outside the asked place), Retrieval ablation results, Why questions missed (full pipeline)

### Community 218 - "Retrieval ablation results"
Cohesion: 0.22
Nodes (8): Guardrails (regex checks shared by typed chat and voice), Hit rate by category, Hit rate by query style, Out-of-scope (fees, cut-offs, salaries), Overall, Place correctness (cited institutes outside the asked place), Retrieval ablation results, Why questions missed (full pipeline)

### Community 219 - "app_wrapper.dart"
Cohesion: 0.05
Nodes (27): loadFromAssets, parse, serialize, StreamsJsonParser, null, splitSqliteList, sqliteBool, sqliteBoolOrNull (+19 more)

### Community 220 - "Retrieval ablation results"
Cohesion: 0.22
Nodes (8): Guardrails (regex checks shared by typed chat and voice), Hit rate by category, Hit rate by query style, Out-of-scope (fees, cut-offs, salaries), Overall, Place correctness (cited institutes outside the asked place), Retrieval ablation results, Why questions missed (full pipeline)

### Community 221 - "Retrieval ablation results"
Cohesion: 0.22
Nodes (8): Guardrails (regex checks shared by typed chat and voice), Hit rate by category, Hit rate by query style, Out-of-scope (fees, cut-offs, salaries), Overall, Place correctness (cited institutes outside the asked place), Retrieval ablation results, Why questions missed (full pipeline)

### Community 222 - "Retrieval ablation results"
Cohesion: 0.22
Nodes (8): Guardrails (regex checks shared by typed chat and voice), Hit rate by category, Hit rate by query style, Out-of-scope (fees, cut-offs, salaries), Overall, Place correctness (cited institutes outside the asked place), Retrieval ablation results, Why questions missed (full pipeline)

### Community 223 - "Retrieval ablation results"
Cohesion: 0.22
Nodes (8): Guardrails (regex checks shared by typed chat and voice), Hit rate by category, Hit rate by query style, Out-of-scope (fees, cut-offs, salaries), Overall, Place correctness (cited institutes outside the asked place), Retrieval ablation results, Why questions missed (full pipeline)

### Community 224 - "_"
Cohesion: 0.22
Nodes (7): _, answer, appHelp, GuidedAiPrompts, intent, intentSchema, trendingTopics

### Community 226 - "local_data_source.dart"
Cohesion: 0.22
Nodes (6): _db, getAllNodes, getNodeChildren, getNodeDetails, getStreamRootNodes, getStreams

### Community 227 - "AiChatRepository"
Cohesion: 0.40
Nodes (3): dispose, send, UnavailableAiChatRepository

### Community 228 - "build_inventory"
Cohesion: 0.42
Nodes (6): build_inventory(), find_database_matches(), identity_key(), load_database_records(), load_verifications(), normalized_words()

### Community 229 - "section_header.dart"
Cohesion: 0.25
Nodes (6): build, padding, SectionHeader, subtitle, title, trailing

### Community 230 - "Automatic screens: grounded vs ungrounded answers"
Cohesion: 0.25
Nodes (7): Automatic screens: grounded vs ungrounded answers, Coverage notes (grounded arm), Fee, cut-off and salary questions, Grounded abstention, Institutes from the database named in an answer, against the records supplied, Money figures (the shipped data holds none), Shape

### Community 231 - "legacy_group_batches/manifest.json"
Cohesion: 0.25
Nodes (7): batch_count, batch_size, batches, database, generated_at, selection, total_records

### Community 232 - "Grounded retrieval: normalise, keyword, place, semantic"
Cohesion: 0.33
Nodes (5): ladderSearch, resolve, expand, correctQuery, search

### Community 235 - "4. UI changes"
Cohesion: 0.33
Nodes (6): 4.1 S3: career list, 4.2 S4: institute page, 4.3 S5: course sheet, 4.4 Accessibility and layout, 4.5 Text, 4. UI changes

### Community 236 - "CareerPath evaluation kit"
Cohesion: 0.33
Nodes (5): CareerPath evaluation kit, Gold rules, Reproduce the offline results (no network, no key), What is here, What still needs a person or a key

## Ambiguous Edges - Review These
- `Draft privacy statement claims no analytics or data-collecting SDKs` → `Anonymous aggregated Firebase Analytics`  [AMBIGUOUS]
  Google_Play_Store_Listing.md · relation: conceptually_related_to
- `Anonymous aggregated Firebase Analytics` → `No third-party sharing, advertising or tracking; only internet permission stated`  [AMBIGUOUS]
  CareerPath_privacy_policy.md · relation: conceptually_related_to
- `Profile, history, bookmarks and settings stored only on device` → `Chats stay on device; question and matching records are sent to Gemini`  [AMBIGUOUS]
  assets/data/ai_guide_help.txt · relation: conceptually_related_to
- `ApiClient with 30-minute in-memory cache and ngrok backend` → `VOICE_AGENT_CONTEXT session map must be updated with voice, search, schema or prefs changes`  [AMBIGUOUS]
  CLAUDE.md · relation: conceptually_related_to

## Knowledge Gaps
- **2823 isolated node(s):** `_db`, `_tables`, `_linkedInstitutesSql`, `_careerInstitutesSql`, `_assetPath` (+2818 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 3648 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **46 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Voice Agent + Data Schema Context` connect `Voice Agent + Data Schema Context` to `Voice Controller Tests`, `voice_settings_service.dart`, `CareerPath Data Statement`, `App Startup and Service Wiring`, `Echo-Aware Barge-In`, `DataSource`, `load_family_batch.py`, `AI Guide Architecture Docs`, `institute_ladder_screen.dart`, `Query normalisation: aliases and spelling correction`, `Live Voice Prompts and Contract`, `Data Expansion Plan`, `Voice Turn Flow`, `Voice path test coverage`, `rate_prompt_repository.dart`, `Research Paper and Related Work`, `Shared hybrid retrieval (keyword + semantic)`, `Multi-Agent Dev Pipeline`?**
  _High betweenness centrality (0.088) - this node is a cross-community bridge._
- **What connects `_db`, `_tables`, `_linkedInstitutesSql` to the rest of the system?**
  _2823 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `App Localization Strings` be split into smaller, more focused modules?**
  _Cohesion score 0.005361930294906166 - nodes in this community are weakly interconnected._
- **Why does `live_audio native audio plugin` connect `Voice Controller Tests` to `Android Echo Cancellation (AEC3)`, `Android Live Audio Plugin`, `Voice Agent + Data Schema Context`, `iOS Audio Volume Handling`?**
  _High betweenness centrality (0.051) - this node is a cross-community bridge._
- **Should `AI Chat Tab Screen` be split into smaller, more focused modules?**
  _Cohesion score 0.01818181818181818 - nodes in this community are weakly interconnected._

### Low-confidence Hints
_AMBIGUOUS edges — the extractor was unsure. Verify before acting on these._

- **What is the exact relationship between `Draft privacy statement claims no analytics or data-collecting SDKs` and `Anonymous aggregated Firebase Analytics`?**
  _Edge tagged AMBIGUOUS (relation: conceptually_related_to) - confidence is low._
- **What is the exact relationship between `Anonymous aggregated Firebase Analytics` and `No third-party sharing, advertising or tracking; only internet permission stated`?**
  _Edge tagged AMBIGUOUS (relation: conceptually_related_to) - confidence is low._