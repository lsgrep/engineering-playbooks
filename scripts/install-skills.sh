#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SKILLS_SRC="${REPO_ROOT}/skills"

TARGETS=("$@")
if [[ ${#TARGETS[@]} -eq 0 ]]; then
  TARGETS=("${HOME}/.claude/skills" "${HOME}/.codex/skills" "${HOME}/.gemini/config/skills")
fi

for target_dir in "${TARGETS[@]}"; do
  mkdir -p "${target_dir}"
  for skill_path in "${SKILLS_SRC}"/*; do
    [[ -d "${skill_path}" && -f "${skill_path}/SKILL.md" ]] || continue
    skill_name="$(basename "${skill_path}")"
    dest="${target_dir}/${skill_name}"
    if [[ -e "${dest}" && ! -L "${dest}" ]]; then
      echo "Refusing to overwrite non-symlink ${dest}" >&2
      exit 1
    fi
    ln -sfn "${skill_path}" "${dest}"
    echo "Linked ${skill_name} -> ${dest}"
  done
done
