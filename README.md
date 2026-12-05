# SABIS Python API

An unofficial Python library for interacting with the **SABIS Digital Platform (SDP)**.

The goal of this project is to provide a clean, intuitive, and Pythonic interface to SDP, abstracting away its underlying API and data structures while retaining the information and functionality exposed by the platform.

> [!WARNING]
> This project is unofficial and is not affiliated with, endorsed by, or supported by SABIS.

> [!CAUTION]
> This project is currently in **alpha**. Some functionality is incomplete, particularly quiz answering and submission. See the [Roadmap](./ROADMAP.md) for the current development status.

## Features

- **Pythonic API:** Navigate SDP using intuitive methods and an ORM-like interface.
- **Flexible querying:** Retrieve and filter collections using `filter()`, `get()`, and related utilities.
- **Typed models:** Data structures are implemented using Pydantic.
- **Data preservation:** Server-provided fields are retained, including fields that are not explicitly parsed.
- **Quiz support:** Retrieve quizzes, start and resume sessions, inspect questions, and work with their components.
- **Session management:** Save and restore authentication sessions.
- **Client compatibility:** Session payloads and grading logic are designed to match the requests sent by the official web client, verified against captured client code.

## Installation

**Requirements:**
- Python 3.12 or later.

Install the package using pip:

```bash
pip install sabis
```

Alternatively, install directly from a local repository checkout:

```bash
git clone <repository-url>
cd <repository-directory>
pip install .
```

## Quick Start

The following example demonstrates how to authenticate, navigate SDP, retrieve a quiz, and inspect its questions.

### 1. Authentication

```python
from sabis import SDPSession

sdp = SDPSession.resume_or_login_and_save(
    path="./save.txt",
    username="your-username",
    password="your-password",
)
```

`resume_or_login_and_save()` handles session persistence. If a valid saved session exists, it can be reused; otherwise, the login flow is performed and the session is saved for subsequent runs.

### 2. Navigating SDP

The library provides an ORM-like interface for navigating platform resources.

```python
# Retrieve the available menu items
menu_items = sdp.get_menu_items()

# Find the Exam Preparation section
exam_prep = menu_items.get(name__icontains="Exam Prep")

# Retrieve a category
category = exam_prep.get_categories().get(
    name__icontains="Course"
)

# Retrieve a quiz
quiz = category.get_quizzes().filter(
    subject__code="O"
).first()
```

### 3. Starting and inspecting a quiz

```python
# Start a quiz
session = quiz.start()

# Inspect its questions
for question in session.questions:
    components = question.get_components()

    for component in components:
        print(
            component.to_markdown(show_answer_key=False)
        )
```

The component interface allows questions to be inspected without requiring the user to work directly with the underlying SDP response structures.

For more examples, see [`example.py`](./example.py).

## Querying

The library provides convenient querying utilities for retrieving individual objects and filtering collections.

### Filtering

Use `filter()` to retrieve objects matching specified conditions:

```python
quizzes = category.get_quizzes().filter(
    subject__code="O",
    name__icontains="Practice"
)
```

### Retrieving a single object

Use `get()` when you want to retrieve an object matching specific conditions:

```python
quiz = category.get_quizzes().get(
    subject__code="O"
)
```

### Retrieving the first result

Use `first()` when you only need the first matching object:

```python
quiz = category.get_quizzes().filter(
    subject__code="O"
).first()
```

The querying interface is designed to make working with SDP resources more intuitive and reduce the need to manually inspect and traverse response data.

## Quiz Support

Quiz functionality is one of the major components of this project.

The library provides abstractions for quiz sessions, questions, and their individual components.

### Supported functionality

The current implementation includes:

- Retrieving quiz listings.
- Starting quiz sessions.
- Resuming quiz sessions.
- Inspecting question components.
- Rendering supported components as Markdown.
- Working with multiple-choice questions.
- Working with InteractiveText components, including their available choices and text.
- Constructing answers for supported question types.

### Component support

The component system is designed to accommodate different question formats used by SDP.

Currently documented component types include:

| Component | Capabilities |
|---|---|
| Content Block | Inspect and render content |
| Multiple Choice | Inspect choices, construct answers, retrieve student answers, and fill in student answers |
| InteractiveText | Inspect text and choices, construct answers |
| Drag and Drop | Inspect choices and text, construct answers |

Some answer-handling operations and submission functionality remain incomplete. Refer to the [Roadmap](./ROADMAP.md) for detailed progress.

## Session Management

SDP sessions require authentication and may expire.

The library provides session persistence through `SDPSession.resume_or_login_and_save()`.

Example:

```python
sdp = SDPSession.resume_or_login_and_save(
    path="./save.txt",
    username="your-username",
    password="your-password",
)
```

The session file allows subsequent executions to reuse saved authentication information when possible.

### Security

Session files contain authentication cookies and must be treated as sensitive credentials.

**Never commit session files or passwords to version control.**

If you use environment variables or a `.env` file to store credentials, ensure that these files are excluded from Git.

Example `.gitignore`:

```gitignore
.env
save.txt
```

## Project Structure

The project is organized around the different resources and functionality exposed by SDP.

The main conceptual areas include:

- **Session management:** Authentication and session persistence.
- **SDP resources:** Access to platform sections and their associated data.
- **Models:** Typed representations of server responses.
- **Querying:** Collection filtering and object retrieval.
- **Quiz system:** Quiz sessions, questions, and component handling.

The implementation aims to keep the public interface separate from the underlying HTTP requests and SDP-specific response structures.

## Roadmap

The project is actively being developed.

Planned improvements include:

- Completing quiz answering and submission.
- Supporting quiz retakes and their associated grading behavior.
- Completing InteractiveText answer handling.
- Expanding support for additional quiz component types.
- Implementing Calendar and Homework functionality.
- Adding Performance functionality, including marks and report cards.
- Improving testing and error handling.
- Expanding documentation.

For a more detailed breakdown of implemented and planned functionality, see:

**[ROADMAP.md](./ROADMAP.md)**

## Development

Contributions and suggestions are welcome.

Areas that would benefit from additional development include:

- Testing and regression coverage.
- Support for additional SDP resources.
- Quiz component implementations.
- Documentation and examples.
- Handling of unexpected or undocumented server responses.

Because SDP is an external platform whose implementation may change, compatibility and regression testing are particularly important.

## Disclaimer

This project is an independent, unofficial implementation intended for educational and personal development purposes.

It is not affiliated with, endorsed by, or supported by SABIS.

Users are responsible for complying with the platform's terms, applicable policies, and relevant laws when using this library.
