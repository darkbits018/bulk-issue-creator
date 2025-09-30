#!/usr/bin/env python3
import os
import sys
import json
import argparse
from string import Template
import requests
from tqdm import tqdm
import yaml


def load_template(path):
    with open(path, 'r', encoding='utf-8') as f:
        return Template(f.read())


def load_metadata(path):
    with open(path, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)


def render_body(tpl, item):
    tags_json = json.dumps(item.get('tags', []), ensure_ascii=False)
    return tpl.safe_substitute(
        title=item.get('title', ''),
        description=item.get('description', ''),
        tags_json=tags_json
    )


def create_issue(repo, token, title, body, labels=None, assignees=None):
    url = f"https://api.github.com/repos/{repo}/issues"
    headers = {
        "Authorization": f"token {token}",
        "Accept": "application/vnd.github+json"
    }
    payload = {"title": title, "body": body}
    if labels:
        payload["labels"] = labels
    if assignees:
        payload["assignees"] = assignees
    r = requests.post(url, headers=headers, json=payload)
    return r


def list_all_issues(repo, token):
    """Lists all open issues in a repository, handling pagination."""
    url = f"https://api.github.com/repos/{repo}/issues"
    headers = {
        "Authorization": f"token {token}",
        "Accept": "application/vnd.github+json"
    }
    params = {'state': 'open', 'per_page': 100}
    issues = []
    while url:
        r = requests.get(url, headers=headers, params=params)
        r.raise_for_status()  # Raise an exception for bad status codes
        issues.extend(r.json())
        url = r.links.get('next', {}).get('url')
        params = {}  # params are only for the first page
    return issues


def find_issue_by_title(repo, token, title):
    # Use the search API for issues
    url = "https://api.github.com/search/issues"
    headers = {
        "Authorization": f"token {token}",
        "Accept": "application/vnd.github+json"
    }
    # Construct the query to search for issues with the exact title in the specified repository
    # `is:issue` ensures we only get issues, not pull requests
    # `state:all` includes open and closed issues
    query = f'"{title}" in:title repo:{repo} is:issue state:all'
    params = {"q": query}
    r = requests.get(url, headers=headers, params=params)
    if r.status_code == 200:
        search_results = r.json().get('items', [])
        # Filter for exact title match, as search can be fuzzy
        for issue in search_results:
            if issue['title'] == title:
                return issue
    return None


def update_issue_labels(repo, token, issue_number, labels):
    url = f"https://api.github.com/repos/{repo}/issues/{issue_number}"
    headers = {
        "Authorization": f"token {token}",
        "Accept": "application/vnd.github+json"
    }
    payload = {"labels": labels}
    r = requests.patch(url, headers=headers, json=payload)
    return r


def check_repo_exists(repo, token):
    url = f"https://api.github.com/repos/{repo}"
    headers = {
        "Authorization": f"token {token}",
        "Accept": "application/vnd.github+json"
    }
    r = requests.get(url, headers=headers)
    if r.status_code == 404:
        print(
            f"Error: Repository '{repo}' not found or you don't have access.")
        print("Please check the repository name and your GitHub token permissions.")
        sys.exit(1)

    # Check for write permissions
    permissions = r.json().get("permissions", {})
    can_write_issues = any([permissions.get('admin'), permissions.get(
        'maintain'), permissions.get('push'), permissions.get('triage')])

    if not can_write_issues:
        print(
            f"Error: Your token does not have permission to create issues in '{repo}'.")
        print("Please grant your Personal Access Token 'Issues (Read & write)' permissions for this repository.")
        print("Or for classic tokens, ensure the 'public_repo' scope is selected.")
        sys.exit(1)


def _add_label_to_issue(repo, token, issue, label_to_add):
    """Helper function to add a label to a given issue object."""
    current_labels = [label['name'] for label in issue.get('labels', [])]
    if label_to_add not in current_labels:
        new_labels = current_labels + [label_to_add]
        resp = update_issue_labels(
            repo, token, issue['number'], new_labels)
        if resp.status_code == 200:
            tqdm.write(
                f"✅ Added label '{label_to_add}' to issue: {issue['title']} (#{issue['number']})")
        else:
            tqdm.write(
                f"❌ Failed to add label to issue: {issue['title']} (#{issue['number']}) {resp.status_code} {resp.text}")
    else:
        tqdm.write(
            f"ℹ️ Label '{label_to_add}' already present on issue: {issue['title']} (#{issue['number']})")


def main():
    parser = argparse.ArgumentParser(
        description="Bulk create GitHub issues from template + metadata")
    parser.add_argument("--repo", required=True,
                        help="owner/repo (e.g. myuser/commit-and-contribute)")
    parser.add_argument(
        "--template", default="issue_template.md", help="path to template file")
    parser.add_argument("--file", default="issues.yaml",
                        help="path to issues metadata YAML")
    parser.add_argument("--token", default=None,
                        help="GitHub token (or set env GITHUB_TOKEN)")
    parser.add_argument("--mode", default="create", choices=["create", "add-label"],
                        help="Operation mode: 'create' new issues or 'add-label' to existing issues.")
    parser.add_argument("--label-to-add",
                        help="GitHub token (or set env GITHUB_TOKEN)")
    parser.add_argument("--dry-run", action="store_true",
                        help="print output instead of creating issues")
    args = parser.parse_args()

    token = args.token or os.getenv("GITHUB_TOKEN")
    if not token and not args.dry_run:
        print("Error: provide --token or set GITHUB_TOKEN env var")
        sys.exit(1)

    if not args.dry_run:
        check_repo_exists(args.repo, token)

    tpl = load_template(args.template)
    items = load_metadata(args.file)
    if not isinstance(items, list):
        print("issues file must be a YAML list")
        sys.exit(1)

    if args.mode == "add-label":
        if not args.label_to_add:
            print("Error: --label-to-add is required when --mode is 'add-label'.")
            sys.exit(1)

        print(
            f"Attempting to add label '{args.label_to_add}' to existing issues...")
        for item in tqdm(items, desc="Processing issues"):
            title_short = item.get("title", "Untitled")
            full_title = f"Add a new blog post: {title_short}"

            if args.dry_run:
                print("---- DRY RUN (Add Label) ----")
                print("Searching for issue:", full_title)
                print(f"Would add label: {args.label_to_add}")
                print("\n")
                continue

            issue = find_issue_by_title(args.repo, token, full_title)
            if issue:
                _add_label_to_issue(args.repo, token, issue, args.label_to_add)
            else:
                tqdm.write(
                    f"⚠️ Issue '{full_title}' not found via search. Falling back to list all issues (this may take a moment)...")
                all_issues = list_all_issues(args.repo, token)
                found_issue = next(
                    (i for i in all_issues if i['title'] == full_title), None)

                if found_issue:
                    _add_label_to_issue(
                        args.repo, token, found_issue, args.label_to_add)
                else:
                    tqdm.write(
                        f"❌ Issue not found even after listing all issues: {full_title}")
    else:  # Default mode: create
        for item in tqdm(items, desc="Creating issues"):
            title_short = item.get("title", "Untitled")
            full_title = f"Add a new blog post: {title_short}"
            body = render_body(tpl, item)
            labels = item.get("labels", [])
            assignees = item.get("assignees", [])

            if args.dry_run:
                print("---- DRY RUN (Create) ----")
                print("Issue Title:", full_title)
                print("Labels:", labels)
                print(body[:1000])  # print a slice so console isn't flooded
                print("\n")
                continue

            resp = create_issue(args.repo, token, full_title,
                                body, labels, assignees)
            if resp.status_code == 201:
                tqdm.write(f"✅ Created: {full_title}")
            else:
                tqdm.write(
                    f"❌ Failed: {full_title} {resp.status_code} {resp.text}")


if __name__ == "__main__":
    main()
