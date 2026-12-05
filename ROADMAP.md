# Roadmap / Features

## By SDP Sections

- [ ] **Calendar:**
  - [ ] Allow access in code
  - [ ] Export as .ics
- [X] **General Information** {needs testing}
- [ ] **Schedules and Timetables:**
  - [ ] Class Timetable
    - [ ] Export as .ics
  - [X] Exam Timetable {needs testing}
  - [X] Other Schedules and Timetables {tested}
- [ ] **Exam Preparation:**
  - [X] Exam Documents / Practice
    - [X] Supports Documents
    - [X] Supports Quiz Listing
    - [X] Quiz start
    - [X] Quiz resume
    - [ ] Quiz submit
    - [ ] Quiz view results
  - [X] Opt-out Exams {tested}
  - [X] Course Practice
    - [X] Supports Quiz Listing
    - [X] Quiz start
    - [X] Quiz resume
    - [ ] Quiz submit
    - [ ] Quiz view results
  - [ ] **Grid:**
    - [X] Support Prep list
    - [ ] View questions
    - [ ] Select questions
    - [ ] Quiz start
    - [ ] Quiz resume
  - [ ] **Homework Assignment:**
  - [ ] **Performance:**
    - [ ] View Marks
    - [ ] View Exam Results
    - [ ] Get Report Cards

## Quiz Support

- [ ] Full Quiz Support
  - [ ] Support Retakes
  - [ ] Multiset
  - [ ] New retake variants
  - [ ] Components:
    - [X] Content Block
    - [X] Multiple Choice:
      - [X] Answer and Get Student Answer
      - [X] Fill in with student answer
      - [ ] Support retake weights
    - [ ] InteractiveText:
      - [ ] Response Open Text
        - [X] View Choices and Text
        - [X] Answer
        - [ ] Get Student Answer
        - [ ] Fill in with student answer
        - [ ] Support retake weights
      - [ ] Drag and Drop
        - [X] View Choices and Text
        - [X] Answer
        - [ ] Get Student Answer
        - [ ] Fill in with student answer
        - [ ] Support retake weights
      - [ ] Checkboxes
        - [ ] View Choices and Text
        - [ ] Answer
        - [ ] Get Student Answer
        - [ ] Fill in with student answer
      - [ ] Drop-down lists
        - [ ] View Choices and Text
        - [ ] Answer
        - [ ] Get Student Answer
        - [ ] Fill in with student answer
      - [ ] Word Interactivities
        - [ ] View Choices and Text
        - [ ] Answer
        - [ ] Get Student Answer
        - [ ] Fill in with student answer
### Component Types Not Implemented Yet

- [ ] **OpenResponse** — standalone open-text answer 
- [ ] **Essay** — rich-text answer via `TextEditor`
- [ ] **InteractiveEquation** — equation answer; sub-object 
- [ ] **PictureInteractivity** — click/drag/identify on an image; sub-objects `IPCheckBoxObject`/`IPCheckBoxCollection`, `IPDragDropObject`/`IPDragDropCollection`, `IPSimpleIdentification`, `WordIdentification`/`IdentificationsCollection`
- [ ] **MatchingItems** — match choices to sets; sub-objects `MatchingItemsSet`, `MatchingItemsChoice`, `MatchingItemsAnswer`
- [ ] **PassageDragAndDrop** — drag tokens into boxes inside a passage; sub-objects `DropBoxObject`, `PassageDragAndDropItem` (also reuses `DropList`, `TextOpenResponse`, `WordIdentification`)
- [ ] **LanguageAcquisition** — staged translation exercises; sub-objects `LAStage`, `LASentence`, `LASentenceTranslations` (also uses `DropList`)

### Quiz-Flow Features Not On The Roadmap Yet

- [ ] Step-by-step mode and parts-dependent questions (`v_StepByStep`, `v_PartsDependent` — the `Version` decoder already parses both, nothing uses them)
- [ ] Multiple question versions / languages (`v_VersionNumber`, `v_LanguageId`, RTL direction — parsed but unused)
- [ ] Dynamic correction: per-component immediate feedback (`DynamicCorrection.js`, distinct from end-of-quiz results)
- [ ] Script toolbar questions (Arabic/script writing toolbar; the library already stores `supports_script_toolbar`)
- [ ] Retake mechanics from the client: `P_CCRetakes` with `CorrectionCreditRule` (full/partial), visited-retake iteration and retake priority lists
## Code Quality (from the December 2026 code review)

- [X] Contain `vcrpy`: lazy import + dev-only dependency, no silent cassette recording
- [X] Harden downloads: reuse `UnifiedSession` (timeout + retries), decode gzip in `download_document`
- [ ] Align `get_file_paths` with the client builder: add `multisetNumber`/`multisetModifiedDate`, send access keys and languages only when non-null
- [ ] Replace the hard-coded `SessionQuizId` sentinel with a named constant and document its origin
- [ ] Restore type-check strictness: `QuizSessionT` in `oop/typing.py`, fix `Question.quiz_session` annotation, re-enable pyright `reportIncompatibleMethodOverride`
- [ ] Hygiene pass: fix `get_by_field` with `AliasChoices`, bound the `RegisteredModel` registry, guard `logout()`, replace `assert` with exceptions, timezone-aware exam timer, small typos

## General Milestones
- [ ] Good Documentation
- [ ] Full Error Taxonomy
