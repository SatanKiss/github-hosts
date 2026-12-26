"""GitHub acceleration domain catalog.

Merged from GitHub520 and ineo6/hosts, with additional common GitHub-related
domains to maximize acceleration coverage.
"""

from __future__ import annotations

# Core domains merged from both projects + common GitHub acceleration targets.
# Keep entries unique and stable-sorted by hostname.
GITHUB_DOMAINS: list[str] = sorted(
    set(
        [
              "actions.githubusercontent.com",
              "alive.github.com",
              "api.github.com",
              "api.githubcopilot.com",
              "api.individual.githubcopilot.com",
              "assets-cdn.github.com",
              "avatars.githubusercontent.com",
              "avatars0.githubusercontent.com",
              "avatars1.githubusercontent.com",
              "avatars2.githubusercontent.com",
              "avatars3.githubusercontent.com",
              "avatars4.githubusercontent.com",
              "avatars5.githubusercontent.com",
              "camo.githubusercontent.com",
              "central.github.com",
              "cloud.githubusercontent.com",
              "codeload.github.com",
              "collector.github.com",
              "collector.githubapp.com",
              "copilot-proxy.githubusercontent.com",
              "copilot-proxy.githubusercontent.com alive.github.com",
              "copilot.githubusercontent.com",
              "default.exp-tas.com",
              "desktop.githubusercontent.com",
              "docs.github.com",
              "education.github.com",
              "favicons.githubusercontent.com",
              "ghcr.io",
              "gist.github.com",
              "github-cloud.s3.amazonaws.com",
              "github-com.s3.amazonaws.com",
              "github-production-release-asset-2e65be.s3.amazonaws.com",
              "github-production-repository-file-5c1aeb.s3.amazonaws.com",
              "github-production-user-asset-6210df.s3.amazonaws.com",
              "github.blog",
              "github.com",
              "github.community",
              "github.dev",
              "github.githubassets.com",
              "github.global.ssl.fastly.net",
              "github.io",
              "github.map.fastly.net",
              "githubapp.com",
              "githubstatus.com",
              "graphql.github.com",
              "live.github.com",
              "media.githubusercontent.com",
              "models.github.ai",
              "npm.pkg.github.com",
              "objects.githubusercontent.com",
              "origin-tracker.githubusercontent.com",
              "pipelines.actions.githubusercontent.com",
              "pkg-containers.githubusercontent.com",
              "pkg.github.com",
              "private-user-images.githubusercontent.com",
              "proxy.enterprise.githubcopilot.com",
              "proxy.githubcopilot.com",
              "raw.github.com",
              "raw.githubusercontent.com",
              "rawcdn.githack.com",
              "support.github.com",
              "tunnels.api.visualstudio.com",
              "uploads.github.com",
              "user-images.githubusercontent.com",
              "vscode-auth.github.com",
              "vscode.dev",
        ]
    )
)

# Domains that are known to be CDN/CNAME-heavy and may benefit from extra
# resolution attempts; kept for future heuristics.
CDN_HINT_DOMAINS: set[str] = {
    "github.global.ssl.fastly.net",
    "github.map.fastly.net",
}
