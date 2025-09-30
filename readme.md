# GitHub Bulk Issue Creator

This script allows you to bulk create GitHub issues from a YAML file and a template. It also supports adding labels to existing issues.

## Features

*   Bulk create GitHub issues from a YAML data source.
*   Use a template file for the issue body.
*   Add labels to existing issues based on title matching.
*   Dry-run mode to preview changes without actually creating issues.
*   Checks for repository existence and permissions before running.

## Prerequisites

*   Python 3
*   pip
*   A [GitHub Personal Access Token](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/creating-a-personal-access-token) with the `repo` scope.

## Installation

1.  Clone this repository.
2.  Install the required Python packages:

    ```bash
    pip install -r requirements.txt
    ```

## Configuration

### 1. `issues.yaml`

This file contains the data for the issues you want to create. It's a YAML list of objects, where each object represents an issue.

**Example `issues.yaml`:**

```yaml
- title: "Introduction to Artificial Intelligence for Beginners"
  description: "Explain what AI is, its basic concepts, and real-world examples like chatbots or recommendation systems."
  tags:
    - "Beginner"
    - "OpenSource"
    - "AI"
  labels:
    - "good first issue"
    - "blog"
  assignees:
    - "user1"
    - "user2"

- title: "What Is AI? A Simple Explanation for Newbies"
  description: "Break down AI concepts in plain language with examples like virtual assistants or image recognition."
  tags:
    - "Beginner"
    - "OpenSource"
    - "AI"
  labels:
    - "good first issue"
    - "blog"
```

### 2. `issue_template.md`

This is a Markdown template for the body of the issues. It uses placeholders that will be replaced with data from `issues.yaml`.

**Available placeholders:**

*   `${title}`: The title of the issue.
*   `${description}`: The description of the issue.
*   `${tags_json}`: A JSON representation of the tags.

**Example `issue_template.md`:**

```markdown
📌 Task: Write and add a new blog post to the community blog.

🗂️ Location:
- Add your post in `/content/posts/`
- Filename format: `YYYY-MM-DD-title-of-post.md`

📝 Post Frontmatter:
---
title: "${title}"
description: "${description}"
tags: ${tags_json}
author: "your-github-username"
date: "YYYY-MM-DD"
social:
  github: "https://github.com/yourusername"
  twitter: "https://twitter.com/yourusername"
---

### Checklist
- [ ] Add blog post Markdown file.
- [ ] Add author profile JSON.
- [ ] Verify formatting with `CONTRIBUTING.md`.
- [ ] Open a Pull Request.
```

## Usage

Set your GitHub Personal Access Token as an environment variable:

```bash
export GITHUB_TOKEN="your_github_token"
```

Or you can pass it as a command-line argument (`--token`).

### Create Issues

```bash
python bulk_create.py --repo "owner/repo" --mode "create"
```

### Add Labels to Existing Issues

This will find issues by their title and add the specified label.

```bash
python bulk_create.py --repo "owner/repo" --mode "add-label" --label-to-add "new-label"
```

### Dry Run

To see what the script would do without actually creating or modifying any issues, use the `--dry-run` flag.

```bash
python bulk_create.py --repo "owner/repo" --mode "create" --dry-run
```

### Command-line Arguments

*   `--repo`: (Required) The GitHub repository in `owner/repo` format.
*   `--template`: Path to the issue template file (default: `issue_template.md`).
*   `--file`: Path to the issues data file (default: `issues.yaml`).
*   `--token`: Your GitHub Personal Access Token.
*   `--mode`: Operation mode. `create` (default) or `add-label`.
*   `--label-to-add`: The label to add when in `add-label` mode.
*   `--dry-run`: If set, the script will only print the planned actions.

## Contributing

Contributions are welcome! Please feel free to submit a pull request.
