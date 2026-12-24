# Never built or run. It exists so Dependabot can see the tools mise.toml pins, because it
# cannot read mise.toml: each line names a tool's official image at the version pinned there.
#
# When Dependabot opens a bump here, check on the tool's releases page that the version has
# been out for seven days, then put the same version in mise.toml in that pull request.
# scripts/test_tool_versions.py fails until both files agree.
FROM ghcr.io/gohugoio/hugo:v0.169.0
FROM ghcr.io/opentofu/opentofu:1.13.13
