#!/bin/bash

set -euo pipefail

# Default to running format check if no arguments provided
if [ $# -eq 0 ]; then
    set -- --check
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

# Allow overriding the project root with an explicit path
if [ -n "${PROJECT_ROOT_OVERRIDE:-}" ]; then
    if [ -d "$PROJECT_ROOT_OVERRIDE" ]; then
        PROJECT_ROOT="$(cd "$PROJECT_ROOT_OVERRIDE" && pwd)"
    else
        printf 'Provided path does not exist: %s\n' "$PROJECT_ROOT_OVERRIDE" >&2
        exit 1
    fi
fi

# Change to project root
cd "$PROJECT_ROOT"

# Colours for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Folders to format
RUFF_FOLDERS="."

# Helper functions
print_header() {
    echo -e "\n${BLUE}=== $1 ===${NC}"
}

print_success() {
    echo -e "${GREEN}✅ $1${NC}"
}

print_error() {
    echo -e "${RED}❌ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠️ $1${NC}"
}

# Check if virtual environment is activated
check_venv() {
    if [ -z "${VIRTUAL_ENV:-}" ]; then
        print_warning "Virtual environment not detected."
        # Attempt auto-activation if a local .venv exists
        local candidate="${PROJECT_ROOT:-.}/.venv/bin/activate"
        if [ -f "$candidate" ]; then
            print_header "Attempting to activate project virtualenv: ${candidate%/bin/activate}"
            # shellcheck disable=SC1091
            # shellcheck source=/dev/null
            if source "$candidate"; then
                print_success "Activated virtual environment: $VIRTUAL_ENV"
            else
                print_warning "Failed to activate virtualenv at $candidate"
                print_warning "Run: source $candidate"
            fi
        else
            if [ -n "${PROJECT_ROOT:-}" ]; then
                print_warning "No .venv found at $PROJECT_ROOT/.venv"
                print_warning "Create one with: python -m venv .venv && source .venv/bin/activate && pip install --group dev"
            else
                print_warning "Create one with: python -m venv .venv && source .venv/bin/activate && pip install --group dev"
            fi
        fi
    else
        print_success "Virtual environment active: $VIRTUAL_ENV"
    fi
}

# Run Ruff formatting, with optional lint fixes during fix mode.
run_ruff() {
    local unsafe_flag=""
    if [ "${2:-}" = "--unsafe" ]; then
        unsafe_flag="--unsafe-fixes"
    fi

    if [ "${1:-}" = "--check" ]; then
        print_header "Checking Ruff formatting"

        # shellcheck disable=SC2086  # RUFF_FOLDERS is intentionally space-separated
        if ! ruff format --check $RUFF_FOLDERS; then
            print_error "Ruff formatting issues found"
            echo "Run './scripts/format.sh --fix' to fix formatting"
            return 1
        fi

        print_success "Ruff formatting check passed"
        return 0
    else
        print_header "Formatting code with ruff"

        # Fix formatting
        # shellcheck disable=SC2086  # RUFF_FOLDERS is intentionally space-separated
        ruff format $RUFF_FOLDERS
        print_success "Code formatted with ruff"

        # Fix linting issues (including import sorting)
        # shellcheck disable=SC2086  # RUFF_FOLDERS is intentionally space-separated
        ruff check --fix $unsafe_flag $RUFF_FOLDERS
        if [ -n "$unsafe_flag" ]; then
            print_success "Code linting issues fixed with ruff (including unsafe fixes)"
        else
            print_success "Code linting issues fixed with ruff"
        fi

        return 0
    fi
}

# Run all format checks
run_format_check() {
    print_header "Running all formatting checks"
    local exit_code=0

    check_venv

    run_ruff --check || exit_code=1

    echo ""
    if [ $exit_code -eq 0 ]; then
        print_success "🎨 All formatting checks passed!"
    else
        print_error "❌ Some formatting checks failed"
        echo ""
        echo "Quick fix command:"
        echo "  ./scripts/format.sh --fix"
    fi

    return $exit_code
}

# Run all format fixes
run_format_fix() {
    local unsafe_param=""
    if [ "${1:-}" = "--unsafe" ]; then
        unsafe_param="--unsafe"
        print_header "Running all formatting fixes (including unsafe fixes)"
    else
        print_header "Running all formatting fixes"
    fi

    check_venv

    run_ruff "" "$unsafe_param"

    echo ""
    if [ -n "$unsafe_param" ]; then
        print_success "🎨 All formatting fixes applied (including unsafe fixes)!"
    else
        print_success "🎨 All formatting fixes applied!"
    fi

    # Show what changed
    if command -v git >/dev/null 2>&1 && [ -d .git ]; then
        if [ -n "$(git status --porcelain)" ]; then
            echo ""
            echo "📝 Files that were formatted:"
            git status --porcelain
        else
            echo ""
            echo "✨ No formatting changes needed - all files were already properly formatted!"
        fi
    fi

    return 0
}

# Parse command line arguments
if [ $# -eq 0 ]; then
    # Default action when no arguments provided
    run_format_check
    exit $?
fi

while [[ $# -gt 0 ]]; do
    case $1 in
        --path|-p)
            if [ -z "${2:-}" ]; then
                print_error "Missing argument for $1"
                exit 1
            fi
            PROJECT_ROOT_OVERRIDE="$2"
            if [ ! -d "$PROJECT_ROOT_OVERRIDE" ]; then
                print_error "Provided path does not exist: $PROJECT_ROOT_OVERRIDE"
                exit 1
            fi
            PROJECT_ROOT="$(cd "$PROJECT_ROOT_OVERRIDE" && pwd)"
            cd "$PROJECT_ROOT"
            shift 2
            ;;
        --ruff)
            run_ruff --check
            exit $?
            ;;
        --ruff-check)
            run_ruff --check
            exit $?
            ;;
        --ruff-fix)
            run_ruff
            exit $?
            ;;
        --ruff-fix-unsafe)
            run_ruff "" --unsafe
            exit $?
            ;;
        --check)
            run_format_check
            exit $?
            ;;
        --fix)
            run_format_fix
            exit $?
            ;;
        --fix-unsafe)
            run_format_fix --unsafe
            exit $?
            ;;
        --help|-h)
            echo "Usage: $0 [OPTION]"
            echo ""
            echo "Ruff formatting for the active Python tree"
            echo ""
            echo "OPTIONS:"
            echo "  --path, -p <path>    Run formatting in specified project path"
            echo "  --check             Check Ruff formatting without modifying files (default)"
            echo "  --fix               Apply Ruff formatting and safe lint fixes"
            echo "  --fix-unsafe        Apply Ruff formatting and lint fixes, including unsafe fixes"
            echo ""
            echo "Ruff-based tools:"
            echo "  --ruff              Check Ruff formatting"
            echo "  --ruff-check        Check Ruff formatting"
            echo "  --ruff-fix          Apply Ruff formatting and safe lint fixes"
            echo "  --ruff-fix-unsafe   Apply Ruff formatting and unsafe lint fixes"
            echo ""
            echo "Examples:"
            echo "  $0                  # Check Ruff formatting"
            echo "  $0 --check          # Check Ruff formatting"
            echo "  $0 --fix            # Apply formatting and safe lint fixes"
            echo "  $0 --fix-unsafe     # Apply formatting and all lint fixes"
            echo "  $0 --ruff           # Check Ruff formatting"
            echo "  $0 --ruff-fix       # Apply formatting and safe lint fixes"
            echo ""
            exit 0
            ;;
        *)
            print_error "Unknown option: $1"
            echo "Use --help for available options"
            exit 1
            ;;
    esac
done
