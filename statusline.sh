#!/bin/bash
# konsole-claude-counter — statusline.sh
#
# A Claude Code statusLine script that shows context window usage,
# session cost, and 5h/7d rate-limit usage — built for Konsole on
# Arch Linux, but works in any terminal that supports ANSI colour.
#
# Claude Code pipes a JSON blob to this script on stdin every time
# the statusline needs to refresh, and prints whatever this script
# writes to stdout. See:
# https://code.claude.com/docs/en/statusline
#
# Requires: bash, jq
#
# License: CC BY-NC-SA 4.0 — see LICENSE

set -euo pipefail

input=$(cat)

# ---- config -----------------------------------------------------
BAR_WIDTH="${CC_BAR_WIDTH:-10}"
SHOW_GIT="${CC_SHOW_GIT:-1}"
SHOW_RATE_LIMITS="${CC_SHOW_RATE_LIMITS:-1}"
SHOW_COST="${CC_SHOW_COST:-1}"
# -------------------------------------------------------------------

GREEN='\033[32m'
YELLOW='\033[33m'
RED='\033[31m'
GREY='\033[90m'
GOLD='\033[38;5;178m'
RESET='\033[0m'

jqf() {
	# jq with a fallback default if the field is null/absent
	echo "$input" | jq -r "$1 // $2" 2>/dev/null || echo "$2"
}

jqn() {
	# raw jq lookup, no fallback — prints the literal string "null" if
	# the field is null/absent, so callers can tell "0" from "not known yet"
	echo "$input" | jq -r "$1" 2>/dev/null || echo "null"
}

bar() {
	# bar <pct> <width> -> filled/empty block string (no colour)
	local pct=$1 width=$2 filled empty
	filled=$(( pct * width / 100 ))
	(( filled > width )) && filled=$width
	(( filled < 0 )) && filled=0
	empty=$(( width - filled ))
	local f e
	printf -v f '%*s' "$filled" ''
	printf -v e '%*s' "$empty" ''
	echo "${f// /█}${e// /░}"
}

colour_for_pct() {
	local pct=$1
	if   (( pct >= 90 )); then echo "$RED"
	elif (( pct >= 70 )); then echo "$YELLOW"
	else echo "$GREEN"
	fi
}

fmt_countdown() {
	# fmt_countdown <unix_epoch_seconds> -> "2h14m" style, or "" if absent
	local resets_at=$1
	[ -z "$resets_at" ] && return
	local now diff
	now=$(date +%s)
	diff=$(( resets_at - now ))
	(( diff < 0 )) && diff=0
	local h=$(( diff / 3600 ))
	local m=$(( (diff % 3600) / 60 ))
	if (( h > 0 )); then
		printf '%dh%02dm' "$h" "$m"
	else
		printf '%dm' "$m"
	fi
}

MODEL=$(jqf '.model.display_name' '"Claude"')
DIR=$(jqf '.workspace.current_dir' '""')
DIRNAME="${DIR##*/}"
[ -z "$DIRNAME" ] && DIRNAME="~"

PCT_RAW=$(jqn '.context_window.used_percentage')
PCT=$(echo "$PCT_RAW" | cut -d. -f1)
[ "$PCT_RAW" = "null" ] && PCT=0
TOKENS_IN=$(jqf '.context_window.total_input_tokens' '0')
CTX_SIZE=$(jqf '.context_window.context_window_size' '200000')

COST=$(jqf '.cost.total_cost_usd' '0')

# ---- line 1: model, dir, git ----
LINE1="${GOLD}[$MODEL]${RESET} 📁 ${DIRNAME}"

if [ "$SHOW_GIT" = "1" ] && git -C "$DIR" rev-parse --git-dir > /dev/null 2>&1; then
	BRANCH=$(git -C "$DIR" branch --show-current 2>/dev/null || true)
	if [ -n "$BRANCH" ]; then
		STAGED=$(git -C "$DIR" diff --cached --numstat 2>/dev/null | wc -l | tr -d ' ')
		MODIFIED=$(git -C "$DIR" diff --numstat 2>/dev/null | wc -l | tr -d ' ')
		GIT_STATUS=""
		[ "$STAGED" -gt 0 ] 2>/dev/null && GIT_STATUS="${GREEN}+${STAGED}${RESET}"
		[ "$MODIFIED" -gt 0 ] 2>/dev/null && GIT_STATUS="${GIT_STATUS}${YELLOW}~${MODIFIED}${RESET}"
		LINE1="${LINE1} | 🌿 ${BRANCH} ${GIT_STATUS}"
	fi
fi

# ---- line 2: context bar + tokens + cost ----
if [ "$PCT_RAW" = "null" ]; then
	LINE2="${GREY}context: warming up…${RESET}"
else
	CTX_COLOUR=$(colour_for_pct "$PCT")
	CTX_BAR=$(bar "$PCT" "$BAR_WIDTH")

	# Human-readable token count, e.g. 15.5k
	TOKENS_H=$(awk -v t="$TOKENS_IN" 'BEGIN { printf "%.1fk", t/1000 }')
	CTX_SIZE_H=$(awk -v t="$CTX_SIZE" 'BEGIN { printf "%.0fk", t/1000 }')

	LINE2="${CTX_COLOUR}${CTX_BAR}${RESET} ${PCT}% (${TOKENS_H}/${CTX_SIZE_H})"
fi

if [ "$SHOW_COST" = "1" ]; then
	COST_FMT=$(awk -v c="$COST" 'BEGIN { printf "$%.2f", c }')
	LINE2="${LINE2} | ${GREY}${COST_FMT}${RESET}"
fi

# ---- line 3: 5h / 7d rate limit bars ----
LINE3=""
if [ "$SHOW_RATE_LIMITS" = "1" ]; then
	FIVE_H=$(jqf '.rate_limits.five_hour.used_percentage' 'null')
	SEVEN_D=$(jqf '.rate_limits.seven_day.used_percentage' 'null')

	if [ "$FIVE_H" != "null" ] || [ "$SEVEN_D" != "null" ]; then
		PARTS=()

		if [ "$FIVE_H" != "null" ]; then
			FH_PCT=$(printf '%.0f' "$FIVE_H")
			FH_RESET=$(jqf '.rate_limits.five_hour.resets_at' 'null')
			FH_COUNTDOWN=""
			[ "$FH_RESET" != "null" ] && FH_COUNTDOWN=" ($(fmt_countdown "$FH_RESET"))"
			FH_COLOUR=$(colour_for_pct "$FH_PCT")
			PARTS+=("5h ${FH_COLOUR}${FH_PCT}%${RESET}${GREY}${FH_COUNTDOWN}${RESET}")
		fi

		if [ "$SEVEN_D" != "null" ]; then
			SD_PCT=$(printf '%.0f' "$SEVEN_D")
			SD_RESET=$(jqf '.rate_limits.seven_day.resets_at' 'null')
			SD_COUNTDOWN=""
			[ "$SD_RESET" != "null" ] && SD_COUNTDOWN=" ($(fmt_countdown "$SD_RESET"))"
			SD_COLOUR=$(colour_for_pct "$SD_PCT")
			PARTS+=("7d ${SD_COLOUR}${SD_PCT}%${RESET}${GREY}${SD_COUNTDOWN}${RESET}")
		fi

		LINE3=""
		for p in "${PARTS[@]}"; do
			if [ -z "$LINE3" ]; then
				LINE3="$p"
			else
				LINE3="${LINE3} ${GREY}|${RESET} ${p}"
			fi
		done
	else
		LINE3="${GREY}usage limits: warming up…${RESET}"
	fi
fi

echo -e "$LINE1"
echo -e "$LINE2"
[ -n "$LINE3" ] && echo -e "$LINE3"

exit 0
