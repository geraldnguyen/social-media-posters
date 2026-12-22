# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.39.1] - 2026-12-22

### Fixed
- Facebook resumable video transfers now retry the same chunk in the existing upload session after transient HTTP/Graph errors, timeouts, connection failures, or malformed successful responses. The default is three retries with 2, 4, and 8 second delays; an explicit `RETRY` / `--retry` policy replaces it without multiplying attempts through the shared retry wrapper.
- Transfer retries honor numeric and HTTP-date `Retry-After` headers, with delays capped at 120 seconds. Permanent authentication and validation failures stop immediately.
- Facebook API failures now log HTTP status, response headers, a bounded body preview, attempt count, and upload session/offset context. Access tokens and sensitive response headers are redacted; successful response headers are available at DEBUG level.
- Resumable uploads follow Facebook's returned byte ranges and reject invalid offsets, stalled transfers, and prematurely truncated files before finalizing the video.

### Testing
- Added regression coverage for HTML error recovery, retry exhaustion and configuration, rate limiting, network failures, safe diagnostics, shared retry interaction, and server-directed video chunks.

## [1.39.0] - 2026-07-13

### Changed
- **Facebook hosted video uploads** — `post-to-facebook` now preserves remote video URLs and sends them directly to the Graph API with `file_url` instead of downloading them locally first.
- **Shared media parsing** — `parse_media_files()` now supports an opt-in hosted-video passthrough mode so platforms that support remote video ingestion can keep the original URL.
- **CLI/help text** — Updated command help and docs to distinguish download-first media handling from direct hosted-video ingestion for Facebook, Instagram, and Threads.

### Testing
- Added `common/test_remote_media_support.py` to verify hosted video URLs are preserved while remote images still follow the existing download path.
- Added Facebook tests covering hosted video routing and the Graph API `file_url` payload.

### Documentation
- Updated the repository README, Facebook/Instagram/Threads action READMEs, and CLI guide to document direct remote-video uploads.

## [1.36.0] - 2026-07-05

### Added
- **Overall retry policy** — Added shared retry support for network requests across the CLI and composite GitHub Actions.
  - Supported formats: `<retries>*immediately`, `<retries>*delay(<seconds>)`, and `<retries>*exp(<seconds>)`.
  - Leaving the retry setting empty preserves fail-immediately behavior.
  - Retry attempts are logged in `DEBUG` mode, including GitHub Actions debug mode.
- **Shared requests integration** — The common utilities now apply the configured retry policy centrally so current and future `post-to-*` flows that use `requests` inherit the same behavior automatically.
- **CLI and action wiring** — Added `--retry` to common CLI options and `retry` inputs to all composite action manifests.

### Changed
- Updated Threads publishing to rely on the new shared retry mechanism instead of a local retry loop.
- Bumped package version to `1.36.0` in `pyproject.toml`, `common/__init__.py`, and `social_cli/__init__.py`.

### Testing
- Added `common/test_retry_mechanism.py` to cover retry parsing and retry execution behavior.
- Updated CLI tests to verify `--retry` wiring.
- Updated Threads tests to reflect shared retry handling.

### Documentation
- Updated the repository README, CLI guide, and action READMEs to document the new retry option.

## [1.35.0] - 2026-07-02

### Added
- **TikTok video posting** — New `post-to-tiktok` action and `social tiktok` CLI command.
  - Supports instant publishing (DIRECT_POST) and scheduled publishing (with `VIDEO_PUBLISH_AT`).
  - Supports local file upload (FILE_UPLOAD, chunked) and remote URL upload (PULL_FROM_URL).
  - Configurable video metadata: privacy level, disable duet/stitch/comment, branded-content toggles, AI-generated-content flag, cover-image timestamp.
  - Scheduling constraints documented: 20 minutes minimum, 10 days maximum from now.
  - Logs a warning when the caption contains URLs (not permitted by TikTok and may cause rejection/shadowban).
  - Supports both access-token auth and refresh-token auth (client_key + client_secret + refresh_token).
  - Automatically queries creator info (allowed duration, privacy levels) at startup; failure is non-fatal.
  - Chunk size is configurable via `TIKTOK_CHUNK_SIZE_MB` (5–64 MB, default 10 MB) and is clamped to the valid range.
  - Full dry-run support (`DRY_RUN=true` / `--dry-run`).
  - Response saved to `tiktok-response.json` when `SAVE_RESPONSE=true` / `--save-response`.
  - GitHub Actions debug mode (`RUNNER_DEBUG`, `ACTIONS_STEP_DEBUG`, `ACTIONS_RUNNER_DEBUG`) auto-enables `DEBUG` logging.
  - `post-to-tiktok/README.md` documents all limitations (video duration, formats, file size, scheduling window, no URLs in captions).
- **CLI `social tiktok` command** — All TikTok-specific options exposed via `social tiktok --help`.

### Changed
- Bumped package version to `1.35.0` in `pyproject.toml`, `common/__init__.py`, `social_cli/__init__.py`.
- Added `tiktok` keyword to `pyproject.toml`.

### Testing
- Added `post-to-tiktok/test_post_to_tiktok.py` with unit tests covering:
  - `TikTokAPI` auth (access token, refresh token flow, error handling)
  - `query_creator_info` (success and non-ok response)
  - `init_video_upload` (FILE_UPLOAD, PULL_FROM_URL, error code)
  - `upload_video_chunks` (single chunk, multiple chunks, HTTP error)
  - `check_publish_status` (immediate complete, polling loop, failure, timeout)
  - `post_to_tiktok()` entry-point (local file, remote URL fallback to PULL_FROM_URL, missing credentials, dry-run, scheduling, URL-in-description warning, save-response)
  - Chunk-size clamping to minimum 5 MB

## [1.33.0] - 2026-06-24

## [1.34.0] - 2026-07-01

### Added
- **Facebook background text posts** - Support `text_format_preset_id` for Facebook Page text posts.
  - Background posts must be text-only (no images or videos) and are limited to **130 characters**.
  - Background posts cannot include links in the post body; use `LINK_IN_COMMENT` / `--link-in-comment` to attach a link as a comment instead.
  - The `TEXT_FORMAT_PRESET_ID` / `--text-format-preset-id` option is available in the action inputs and the `social` CLI `facebook` command.

### Changed
- Bumped package version to `1.34.0`.


### Added
- **Link-in-comment posting** - Added optional post-then-comment workflow for all current posting actions and CLI commands.
  - If `LINK_IN_COMMENT` (env var) or `--link-in-comment` (CLI option) is specified, the CLI/action will publish the main content first, then attach the provided link as a comment/reply on the post.
  - If `PIN_LINK_COMMENT` (env var) or `--pin-link-comment` (CLI flag) is also specified, a best-effort attempt is made to pin the link comment. For platforms where the API does not support comment pinning, a warning is logged and execution continues.
  - The `SAVE_RESPONSE` feature continues to save the main post response only, not the comment.
  - Link-in-comment is skipped (with a log message) for scheduled posts (Facebook, Mastodon, YouTube private/scheduled).
- **Threads reply support** - `ThreadsAPI.create_media_container()` now accepts an optional `reply_to_id` parameter to create a reply thread.
- **LinkedIn comment support** - New `LinkedInAPI.post_comment()` method to post comments on published posts.
- **Instagram comment support** - New `InstagramAPI.post_comment()` and `InstagramFBAPI.post_comment()` methods to add comments via the Graph API.
- **Dailymotion comment support** - New `DailymotionAPI.post_comment()` method to post comments on uploaded videos.
- **Dry-run output** - `dry_run_guard` now displays `LINK IN COMMENT` and `Pin` information when those options are set.
- **CLI options** - Added `--link-in-comment` and `--pin-link-comment` to common CLI options so every command can leverage the feature.
- **GitHub Action inputs** - Added `link-in-comment` and `pin-link-comment` inputs to all action manifests and mapped them to `LINK_IN_COMMENT` / `PIN_LINK_COMMENT`.

### Changed
- Integrated link-in-comment logic into all posting flows across:
  - X (reply tweet), Facebook (Graph API comment), Threads (reply container), LinkedIn (socialActions comment), Instagram (Graph API comment for both original and via-FB scripts), Bluesky (AT Protocol reply), Mastodon (reply status), YouTube (commentThreads.insert), and Dailymotion (video comment).
- Updated package versions to `1.33.0` in:
  - `pyproject.toml`
  - `common/__init__.py`
  - `social_cli/__init__.py`

### Testing
- Added `common/test_link_in_comment.py` with unit tests covering:
  - Dry-run guard displays link-in-comment and pin-link-comment info
  - Link-in-comment not triggered when env var is absent
  - Link-in-comment triggered when env var is set

## [1.32.0] - 2026-06-22

### Added
- **Save post response to JSON** - Added optional response persistence for all current posting actions and CLI commands.
  - New shared helper saves a `<social>-response.json` file when `SAVE_RESPONSE=true` (or equivalent truthy values).
  - Saved payload includes:
    - `success` (`true`/`false`)
    - `error` (brief error text on failures)
    - `post_id` (or video/comment identifier when available)
    - `post_url` (when available)
- **CLI option** - Added `--save-response` to common CLI options so every command can enable response file output.
- **GitHub Action input** - Added `save-response` input to all action manifests and mapped it to `SAVE_RESPONSE`.

### Changed
- Integrated response persistence into all posting flows across:
  - X, Facebook (posts + comments), Instagram (both methods), Threads, LinkedIn, Bluesky, YouTube, Dailymotion, and Mastodon.
- Added failure-path persistence before centralized error handling so failures can also emit response files when enabled.
- Updated package versions to `1.32.0` in:
  - `pyproject.toml`
  - `common/__init__.py`
  - `social_cli/__init__.py`

### Testing
- Added new unit tests in `common/test_save_post_response.py` to cover:
  - save enabled/disabled behavior,
  - failure payload shape,
  - normalized output file naming.
- Updated CLI tests to verify `--save-response` appears in help and sets `SAVE_RESPONSE=true`.

### Documentation
- Updated parent and action-level documentation to include `SAVE_RESPONSE` / `--save-response` behavior and output file format.

## [1.31.0] - 2026-06-17

### Added
- **Mastodon support** - Added new `post-to-mastodon` GitHub Action and `mastodon` CLI command.
  - Supports status updates (toots) using the Mastodon REST API.
  - Supports configurable Mastodon server address (e.g., `me.dm`, `mastodon.social`).
  - Supports uploading multiple media files (images or videos) using API v2 with automatic fallback to API v1.
  - Supports scheduled publishing using `scheduled-publish-time` (ISO 8601 or offset formats like `+1d`, `+2h`, `+30m`).
  - Full templating support for post content using standard templating utilities.
  - Supports dry-run mode and detailed logging for troubleshooting.
  - Proper cleanup of temporary downloaded media files.

## [1.30.0] - 2026-06-13

### Added
- **Dailymotion support** - Added new `post-to-dailymotion` GitHub Action and `dailymotion` CLI command.
  - Supports video uploads using Dailymotion API.
  - Implements Client Credentials OAuth2 flow for authentication.
  - Supports video metadata: title, description, tags, channel (category), and "made for kids" flag.
  - Supports scheduled publishing using `publish-at` (ISO 8601 or offset format).
  - Supports remote video file downloads (URLs).
  - Full templating support for video title and description.
  - Dry-run mode for verification before posting.

## [1.29.0] - 2026-06-10

### Fixed
- **Intermittent network timeouts** - Increased default request timeouts to improve reliability in slow network conditions.
  - Increased TLNW URL shortener timeout from 10s to 30s.
  - Increased remote JSON fetching (`CONTENT_JSON`) timeout from 10s to 30s.
  - Increased media download timeout from 10s to 30s.
  - Increased Bluesky metadata and thumbnail download timeouts to 30s.
  - Increased Threads link accessibility check timeout from 5s to 15s.

## [1.28.0] - 2026-05-29

### Added

- Added support for the `||` operator in template expressions.
  - `||` is available anywhere `|` is used in templating pipelines.
  - When the left-hand value is truthy, `||` short-circuits and returns that value immediately.
  - When the left-hand value is not truthy, the right-hand side is evaluated as either:
    - a value expression (for example `json.permalink` or `'fallback'`), or
    - a function expression (for example `or json.permalink`) that receives the original non-truthy value.

### Testing

- Added unit tests in `common/test_templating_utils_v1_28_0.py` covering:
  - truthy and falsy `||` behavior,
  - value-expression fallbacks,
  - function-expression fallbacks,
  - `||` short-circuiting across right-hand-side pipelines,
  - chained `||` expressions.

## [1.27.0] - 2026-05-28

### Added

- **TLNW URL shortener template operation** - Added `tlnw:shorten_url` pipe operation for templated content.
  - Sends `POST https://go.tlnw.uk/shorten` with `x-client-id` and `x-client-secret` headers.
  - Uses `TLNW_CLIENT_ID` and `TLNW_CLIENT_SECRET` environment variables for TLNW credentials.
  - Accepts a URL value from template pipelines and returns the `short` URL from TLNW response.
  - Supports both `tlnw:shorten_url` and `tlnw:shorten_url()` syntax.

### Testing

- Added unit tests for TLNW shortener operation success path, optional-parentheses usage, missing credentials, and invalid API response handling.

### Documentation

- Updated templating documentation in `README.md` and `social_cli/GUIDE.md` with TLNW shortener usage and required environment variables.

## [1.26.0] - 2026-05-27

### Added

- **GitHub Actions debug auto-detection** - Logging now defaults to `DEBUG` when GitHub Actions step debugging is enabled and no explicit `LOG_LEVEL` is provided.

### Changed

- **Shared env resolution** - `get_optional_env_var("LOG_LEVEL", ...)` now recognizes GitHub Actions debug mode and falls back to `DEBUG` after checking explicit environment and JSON configuration values.
- **CLI help text** - The `--log-level` option now documents the automatic GitHub Actions debug behavior.

### Testing

- Added unit tests covering GitHub Actions debug detection, explicit `LOG_LEVEL` precedence, and CLI help output.

## [1.25.0] - 2026-04-05

### Added

- **Threads Link Attachment Validation** - Comprehensive fix for intermittent "invalid link attachment" errors
  - New `validate_link_url()` function to validate link URL format
  - New `check_link_accessibility()` function to pre-check if link is reachable
  - Validates that links start with `http://` or `https://`
  - Pre-publishes link accessibility check with 5-second timeout
  - Provides clear error messages for invalid link formats
  - Gracefully logs warnings if link is temporarily unavailable but continues processing

- **Threads Retry Logic** - Automatic retry mechanism for transient publishing failures
  - Enhanced `publish_media()` method with retry capability (configurable, default 3 attempts)
  - Exponential backoff strategy: 2s → 4s → 8s between retries
  - Intelligent error detection: retries on `is_transient=true` flag or HTTP 429, 5xx status codes
  - Detailed logging of all retry attempts with timestamps
  - Clear distinction between transient and non-transient errors

- **Fixed Link Attachment Format** - Corrected API data structure
  - Changed link attachment from raw string to JSON object format: `{"url": "link_url"}`
  - Matches Threads API's expected data structure
  - Resolves validation errors caused by incorrect format

### Changed

- **`post_to_threads.py`**
  - Added `urlparse` import for URL validation
  - Implemented link validation before container creation
  - Implemented link accessibility pre-check before publishing
  - Enhanced `create_media_container()` to send link as JSON object
  - Enhanced `publish_media()` with retry logic and exponential backoff
  - Updated logging to be more descriptive for troubleshooting

### Testing

- **New Unit Tests** - Comprehensive test coverage for link validation and retry logic
  - `TestValidateLinkUrl` class: 12 tests covering URL format validation
    - Valid HTTPS/HTTP URLs, URLs with query params and fragments
    - Invalid URLs: no scheme, wrong scheme, empty, None, whitespace, non-strings
  - `TestCheckLinkAccessibility` class: 8 tests covering accessibility checks
    - Successful responses (200, 301), failed responses (404, 500)
    - Timeout and connection error handling
    - Custom timeout configuration
  - `TestThreadsAPICreateMediaContainer` class: 2 tests for container creation
    - Text + link attachment with proper JSON object format
    - Image media type detection
  - `TestThreadsAPIPublishMediaRetry` class: 5 tests for retry logic
    - Successful first attempt (no retries)
    - Retry on transient errors with exponential backoff
    - Retry on server errors (503)
    - Fail immediately on non-transient errors
    - Fail after exhausting max retries
  - All 27 tests passing successfully

### Documentation

- Updated `post-to-threads/README.md` with:
  - New "Link Attachment Validation" section explaining the feature
  - Notes about automatic link accessibility checks
  - Troubleshooting guide for link-related errors
  - Examples of valid link formats
  - Information about automatic retry behavior

- Updated main `README.md` with:
  - v1.24.0 feature summary in features section
  - Link validation improvements for Threads posting

### Bug Fixes

- **Threads Link Attachment Issues** - Fixed intermittent publishing failures
  - Issue: Retry usually successful suggests transient/timing issue
  - Root cause 1: Incorrect link format (raw string instead of JSON object)
  - Root cause 2: No validation before API call
  - Root cause 3: No retry mechanism for transient failures
  - Root cause 4: Race condition when Threads API validates link accessibility at publish time
  - All fixed in this release

## [1.23.0] - 2026-02-15

### Added

- **Extended Image Format Support** - Expanded image file extensions across all platforms
  - Added `.webp` (WebP format) support to Facebook, LinkedIn, Instagram, Threads
  - Added `.bmp` (Bitmap) support to all platforms
  - Added `.tiff`, `.tif` (TIFF format) support to all platforms
  - Updated `post_to_facebook.py`, `post_to_linkedin.py`, `post_to_instagram.py`, `post_to_instagram_via_fb.py`, `post_to_threads.py`, and `post_to_bluesky.py`

- **Extended Video Format Support** - Expanded video file extensions across all platforms
  - Added `.wmv` (Windows Media Video) support
  - Added `.mpg`, `.mpeg` (MPEG formats) support
  - Added `.webm` (Web Video) support
  - Added `.flv` (Flash Video) support
  - Added `.m4v` (iTunes Video) support
  - Added `.mkv` (Matroska Video) support
  - Added `.3gp`, `.3g2` (Mobile Video) support
  - Added `.ogv` (Ogg Video) support
  - Updated `post_to_facebook.py`, `post_to_instagram.py`, `post_to_instagram_via_fb.py`, and `post_to_threads.py`

### Changed

- **File Extension Lists** - Updated extension checking logic in all post-to-* scripts
  - Facebook: Now supports 8 image formats and 13 video formats (previously 4 and 3)
  - LinkedIn: Now supports 8 image formats (previously 4)
  - Instagram: Now supports 13 video formats (previously 2)
  - Threads: Now supports 8 image formats and 13 video formats (previously 4 and 2)
  - Bluesky: Now supports 8 image formats (previously 5)
  - All changes are backward compatible with existing media files

## [1.22.0] - 2026-02-11

### Added

- **Video/Reel Title Support** - Facebook video and reel posts now support titles
  - Added `POST_TITLE` environment variable support in `post_to_facebook.py`
  - Added `post-title` input parameter to GitHub Action (`action.yml`)
  - Added `--post-title` CLI option to `social` command for Facebook
  - Title is included in both simple and resumable video upload methods
  - Title parameter is optional - videos can still be posted without a title
  - Only applies to video files (`.mp4`, `.mov`, `.avi`) - ignored for images and text posts

### Changed

- **Video Upload Functions** - Updated to accept and process title parameter
  - Modified `upload_video()` function signature to include optional `title` parameter
  - Modified `_upload_video_simple()` to include title in upload data
  - Modified `_upload_video_resumable()` to include title in finish phase data
  - Backward compatible - existing code without title parameter continues to work

### Testing

- **New Unit Tests** - Added comprehensive test coverage for video title feature
  - Added `TestVideoTitleSupport` class with 4 test cases
  - Tests cover both simple and resumable upload with and without title
  - Tests verify backward compatibility (title parameter is optional)
  - Updated existing tests to handle new function signatures
  - All 18 video-related tests passing successfully

### Documentation

- Updated `post-to-facebook/README.md` with:
  - New "Video/Reel Titles" section explaining the feature
  - Examples showing how to use the `post-title` parameter
  - Updated inputs table to include `post-title` parameter
  - Updated features list to highlight title support
- Updated version numbers in package files (to be done)

## [1.21.0] - 2026-02-11

### Added

- **Enhanced Input Validation** - New validation for FB_POST_ID and VIDEO_ID parameters
  - New `is_value_empty_or_na()` utility function in `common/social_media_utils.py`
  - Treats empty strings, whitespace, and "N/A" variations as empty/invalid values
  - Supported N/A variations: "N/A", "n/a", "n.a", "n.a.", "na", "n a", "not applicable", "notapplicable", "not-applicable" (all case-insensitive)
  - Comprehensive unit tests with 16 test cases covering all variations
  - Prevents accidental posting when placeholder values are used

### Changed

- **Facebook Comment Posting** - Enhanced `post_to_facebook.py` to validate `FB_POST_ID`
  - Now treats N/A and its variations as empty (switches to new post mode instead of comment mode)
  - Added import for `is_value_empty_or_na` function
  - Updated validation logic to use `is_value_empty_or_na()` instead of simple truthiness check
  - Maintains backward compatibility with existing behavior

- **YouTube Video Update** - Enhanced `update_youtube.py` to validate `VIDEO_ID`
  - Now explicitly validates that VIDEO_ID is not empty or N/A variation
  - Exits with clear error message if VIDEO_ID is invalid
  - Added import for `is_value_empty_or_na` function
  - Prevents failed API calls with invalid video IDs

### Testing

- **New Unit Tests**
  - Added `test_value_validation.py` with 16 tests for `is_value_empty_or_na()` function
  - Added integration tests in `test_post_to_facebook.py` for FB_POST_ID validation
  - Added integration tests in `test_update_youtube.py` for VIDEO_ID validation
  - All tests passing successfully

### Documentation

- Updated version numbers in:
  - `pyproject.toml` (1.20.0 → 1.21.0)
  - `common/__init__.py` (1.19.0 → 1.21.0)
  - `social_cli/__init__.py` (1.20.0 → 1.21.0)

## [1.20.0] - 2026-02-10

### Added

- **Facebook Comment Posting** - New functionality to post comments on Facebook posts
  - New `FB_POST_ID` parameter to specify which post to comment on
  - When `FB_POST_ID` is provided, content is posted as a comment instead of a new post
  - Support for text content in comments
  - Support for links in comment text (included as part of the message)
  - Support for media URLs in comment text (Facebook API limitation - direct media upload not supported for comments)
  - Automatic detection: if `FB_POST_ID` is present, switches to comment mode; otherwise creates a new post
  - Full integration with existing templating engine and utilities
  - Dry-run mode support for testing without actual posting
  - `FB_PAGE_ID` is no longer required when posting comments (only `FB_ACCESS_TOKEN` and `FB_POST_ID` are needed)

- **CLI Enhancement**
  - Added `--fb-post-id` option to `social facebook` command
  - Updated command description to reflect comment posting capability
  - `--fb-page-id` now marked as optional in help text (required for posts, not for comments)

- **GitHub Action Enhancement**
  - Added `fb-post-id` input parameter to action.yml
  - Updated input descriptions to clarify post vs comment usage
  - Added `comment-id` and `comment-url` outputs for comment posting
  - `page-id` input now marked as optional (required for posts, not for comments)

- **Unit Tests**
  - New `TestCommentPosting` test class with 3 comprehensive tests
  - Tests for basic comment posting
  - Tests for comments with links
  - Tests for comments with media URLs
  - All 14 tests passing successfully (3 new + 11 existing)

### Changed

- **post_to_facebook.py** - Enhanced to support both post and comment modes
  - Added `post_comment()` function for posting comments
  - Modified `post_to_facebook()` to detect `FB_POST_ID` and switch modes accordingly
  - Comment mode includes warnings for limitations (no direct media upload, no scheduling)
  - Maintains backward compatibility - existing post functionality unchanged

### Notes

- **Limitations of Facebook Comment API**:
  - Comments cannot include directly uploaded media files (only URLs in text)
  - Comments cannot be scheduled (Facebook API restriction)
  - Rich link previews are not supported in comments (only in posts)
  - When media files are provided for comments, URLs are included in text if they're remote URLs; local files generate warnings

### Documentation

- README.md will be updated with comment posting examples and usage instructions
- CLI GUIDE.md will be updated with comment posting examples
- All documentation updated to version 1.20.0

## [1.19.0] - 2026-02-02

### Added

- **Instagram via Facebook with Resumable Upload** - Upload local video files to Instagram
  - New `post_to_instagram_via_fb.py` script with resumable upload support
  - Direct upload of local video files to `rupload.facebook.com`
  - Supports both local video files and public URLs for videos
  - Images still require public URLs (Instagram API requirement)
  - Automatic video processing status monitoring before publishing
  - Support for both single media and carousel posts (up to 10 items)
  - Comprehensive error handling and detailed logging
  - Full integration with existing templating engine and utilities
  - Dry-run mode for testing without actual posting
  
- **Documentation Updates**
  - Updated `post-to-instagram/README.md` with v1.19.0 features
  - Clear explanation of resumable upload workflow
  - Detailed environment variables reference
  - Usage examples for local video files and URLs
  - Examples for both original and via-Facebook methods
  
- **Unit Tests**
  - New `test_post_to_instagram_via_fb.py` with 12 comprehensive tests
  - Tests for InstagramFBAPI class methods
  - Tests for container operations and publishing
  - Tests for dry-run mode and error handling
  - All tests passing successfully

### Changed

- **Instagram Posting Options** - Now offers two methods:
  - Original method: Uses Instagram-specific access token (URLs only)
  - FB method (new): Uses Facebook access token with resumable upload for videos
  
### Technical Details

- Uses Instagram Graph API with Facebook access token
- Videos: Resumable upload to `rupload.facebook.com` for local files, or direct URL
- Images: Require public URLs (Instagram API limitation)
- Supports Facebook access tokens with `instagram_content_publish` permission
- Compatible with Instagram Business and Creator accounts linked to Facebook Pages
- Implements Instagram's resumable upload protocol per official documentation

### Benefits

- **Local Video Upload**: No need to host videos separately before posting
- **Reliable Transfer**: Resumable upload ensures large videos upload successfully
- **Flexibility**: Supports both local files and URLs for videos
- **Simplified Workflow**: Upload and post in a single operation

## [1.18.0] - 2026-01-24

### Added

- **Facebook Multi-Image Support** - Attach multiple images to a single Facebook feed post
  - Uploads multiple images as unpublished media and attaches them to one post using `attached_media` parameter
  - Supports up to 4 images per post (Facebook limit)
  - Maintains proper error handling and logging for upload failures
  - Only supports images; mixed media types (photos + videos) are explicitly rejected with clear error messages

### Changed

- **Facebook Media Handling** - Improved logic for multiple media files
  - Separates image and video files for appropriate handling
  - Uses Facebook's `attached_media` API for multiple images instead of separate posts
  - Better validation and error messages for unsupported combinations

### Fixed

- **UTF-8 Encoding for JSON Config Files** - Resolved codec errors with non-ASCII characters
  - Added explicit `encoding='utf-8'` when opening JSON configuration files
  - Prevents `'charmap' codec can't decode byte` errors on Windows systems
  - Ensures proper handling of international characters in JSON configs

- **Facebook API Parameter Format** - Fixed `attached_media` parameter serialization
  - Serializes `attached_media` array as JSON string for API compatibility
  - Resolves "param attached_media must be an array" error from Facebook Graph API

## [1.17.0] - 2026-01-16

### Added

- **Optional Parentheses in Template Functions** - Cleaner template syntax
  - Function calls can now omit parentheses: `@{json.items | join ' '}` instead of `@{json.items | join(' ')}`
  - Single quotes around literal strings are still required
  - Comma separator between parameters is optional in non-parentheses format
  - Works with all template operations: `each:prefix`, `join`, `join_while`, `or`, etc.

- **JSON Expressions as Function Parameters** - Dynamic parameter values
  - Use `json.xxx` expressions directly as function parameters
  - Example: `@{json.items | each:prefix json.tag_prefix}` uses the value of `json.tag_prefix` as the prefix
  - Works with both parentheses and non-parentheses syntax
  - Applies to all operations that accept string parameters

- **`or` Operation** - Coalesce behavior for template values
  - Returns the first truthy (non-null, non-empty, non-blank) value
  - Syntax: `@{json.youtube_link | or json.permalink}`
  - Supports chaining: `@{json.primary | or json.secondary | or json.tertiary}`
  - Works with both literal strings and JSON expressions as fallback values
  - Handles null, empty strings, and whitespace-only strings as falsy

### Changed

- **Template Engine Enhancements**
  - Improved handling of null and empty values in JSON paths
  - Better distinction between "path not found" and "path found with empty/null value"
  - Enhanced argument resolution to support both literal strings and JSON expressions

### Tests

- Added 16 comprehensive unit tests for v1.17.0 features
- All existing 129 tests continue to pass
- Test coverage for optional parentheses, JSON expressions as parameters, and `or` operation

### Documentation

- Updated README.md with v1.17.0 template features and examples
- Updated social_cli/GUIDE.md with advanced templating examples
- Added complete documentation for new syntax features

## [1.16.0] - 2026-01-15

### Added

- **Facebook Post Scheduling** - New scheduling support for Facebook posts
  - Schedule posts for future publication with `SCHEDULED_PUBLISH_TIME` parameter
  - Support for ISO 8601 datetime format (e.g., "2024-12-31T23:59:59Z")
  - Support for offset format: `+<offset><time-unit>` (e.g., "+1d", "+2h", "+30m")
    - `d` for days
    - `h` for hours
    - `m` for minutes
  - Applies to text posts, photo uploads, and video uploads
  - Automatically sets post to unpublished when scheduling is enabled
  - Returns `scheduled-time` output for GitHub Actions workflows

- **YouTube Scheduling Offset Format** - Enhanced YouTube scheduling capabilities
  - Extended existing `VIDEO_PUBLISH_AT` parameter to support offset format
  - Backward compatible with existing ISO 8601 format
  - Same offset format as Facebook: `+<offset><time-unit>`
  - Examples: "+1d" (1 day), "+2h" (2 hours), "+30m" (30 minutes)

- **Scheduling Utilities** - New common utilities for time parsing
  - `parse_scheduled_time()` function in `social_media_utils.py`
  - Handles both ISO 8601 and offset formats
  - Converts all times to UTC
  - Comprehensive error handling for invalid formats
  - 21 unit tests covering all edge cases

- **CLI Enhancements**
  - Added `--scheduled-publish-time` option for Facebook command
  - Updated `--video-publish-at` help text for YouTube command
  - Clear documentation of offset format in CLI help

### Changed

- **Documentation Updates**
  - Updated post-to-facebook/README.md with scheduling examples
  - Updated post-to-youtube/README.md with offset format examples
  - Added scheduling section to Facebook README explaining both formats
  - Updated version references from v1.15.1 to v1.16.0
  - Added comprehensive examples for both ISO 8601 and offset formats

- **API Changes**
  - `upload_photo()` now accepts optional `scheduled_publish_time` parameter
  - `upload_video()` now accepts optional `scheduled_publish_time` parameter
  - `_upload_video_simple()` now accepts optional `scheduled_publish_time` parameter
  - `_upload_video_resumable()` now accepts optional `scheduled_publish_time` parameter

### Testing

- Created `test_scheduling_utils.py` with 21 comprehensive tests
  - Tests for ISO 8601 parsing (with/without timezone, various formats)
  - Tests for offset format parsing (days, hours, minutes)
  - Tests for error handling (invalid formats, negative values, bad units)
  - Tests for edge cases (empty strings, whitespace, zero offsets)
- Updated existing Facebook tests to accommodate new scheduling parameter
- All tests pass successfully

## [1.15.1] - 2026-01-14

### Added

- **YouTube Video Update Script** - New `update_youtube.py` script in the post-to-youtube folder
  - Update video metadata for existing YouTube videos
  - Support for updating title, description, tags, and category
  - Support for updating privacy status, embeddable, license, and stats visibility settings
  - Support for updating made-for-kids and synthetic media flags
  - Full templating support for dynamic content updates
  - Dry-run mode for testing updates before applying them
  - Proper error handling and detailed logging
  - Fetches current video details before updating to preserve unchanged fields

- **CLI Command for Video Updates** - New `update-youtube` command in the social CLI
  - Exposes all video update functionality via command-line interface
  - Supports all authentication methods (OAuth refresh token, service account)
  - Consistent with other CLI commands in the project
  - Examples: `social update-youtube --video-id VIDEO_ID --video-title "New Title"`

- **Comprehensive Unit Tests** - New test suite for update_youtube functionality
  - Tests for YouTubeUpdateAPI class initialization with various auth methods
  - Tests for get_video functionality
  - Tests for updating individual fields (title, description, tags, etc.)
  - Tests for updating multiple fields simultaneously
  - Tests for error handling (missing video ID, video not found, etc.)
  - All 16 tests pass successfully

### Changed

- **Documentation Updates**
  - Updated post-to-youtube/README.md with update video functionality
  - Added examples for using the update script via CLI and Python
  - Added environment variable reference for video updates
  - Added dry-run mode examples for updates
  - Updated features list to highlight update capability

### Fixed

- **Package Build Configuration** - Resolved module import errors and build failures (January 6, 2026)
  - Fixed `ModuleNotFoundError: No module named 'post_to_youtube'` when using the CLI
  - Fixed `error: package directory 'post-to-bluesky' does not exist` during `python -m build`
  - Created `__init__.py` files in all `post-to-*` directories to make them valid Python packages
  - Updated `MANIFEST.in` to properly include `post-to-*` directories with only `.py` and `.yml` files
  - Removed incorrect package configuration from `pyproject.toml` that referenced non-existent package directories
  - CLI now uses dynamic path-based imports instead of treating `post-to-*` folders as installed packages
  - Package can now be successfully built with `python -m build` and uploaded to PyPI
  - Both source distribution (sdist) and wheel builds now work correctly in isolated environments
  - `post-to-*` directories are now included as data files rather than separate packages
  - Scripts are loaded dynamically at runtime using `sys.path` manipulation
  - Maintains backward compatibility with existing functionality

## [1.13.0] - 2026-01-04

### Changed

- **Facebook Video Upload API** - Updated video posting to use Facebook's resumable upload API
  - Implemented chunked upload for large video files to prevent timeout errors
  - Videos larger than 5MB (configurable via `VIDEO_UPLOAD_THRESHOLD_MB`) use resumable upload with 4MB chunks
  - Videos smaller than the threshold use simple direct upload for efficiency
  - Extended timeout to 5 minutes for each chunk upload
  - Three-phase upload process: start session, transfer chunks, finish upload
  - Detailed progress logging for each chunk transfer
  - Proper error handling for session initialization and upload failures
  - Maintains backward compatibility with existing functionality
  - See: https://developers.facebook.com/docs/video-api/guides/publishing

### Added

- **Unit Tests** for Facebook video upload functionality (`post-to-facebook/test_post_to_facebook.py`)
  - Tests for small video simple upload method
  - Tests for large video resumable upload method
  - Tests for upload session start, transfer, and finish phases
  - Tests for chunked upload with multiple chunks and correct offsets
  - Tests for error handling (missing session ID, finish phase failure)
  - Tests for photo upload functionality

### Updated

- Documentation in `post-to-facebook/README.md` with new video upload improvements section
- Environment variable `VIDEO_UPLOAD_THRESHOLD_MB` for customizing upload method selection
- 00-PROMPTS.MD to mark v1.13.0 requirement as completed

### Fixed

- Facebook video upload timeout error: `('Connection aborted.', TimeoutError('The write operation timed out'))`
- Large video files can now be uploaded reliably without connection timeouts

## [1.12.0] - 2026-01-03

### Added

- **CLI Wrapper (`social` command)** - A unified command-line interface for all post-to-XYZ scripts
  - Single `social` command with subcommands for each platform (x, facebook, instagram, threads, linkedin, youtube, bluesky)
  - Common options across all commands: `--dry-run`, `--input-file`, `--content-json`, `--log-level`, `--post-content`, `--media-files`, `--max-download-size-mb`
  - Platform-specific options for API credentials and posting parameters
  - Version and help commands built-in
  - Seamless integration with existing post-to-XYZ Python scripts
  - Environment variable support through command-line options
  - Compatible with all templating engine features
  
- **Package Configuration** (`pyproject.toml`)
  - Installable Python package: `pip install social-media-posters`
  - Optional dependencies for each platform: `pip install -e ".[x]"`, `pip install -e ".[all]"`, etc.
  - Entry point: `social` command available after installation
  
- **Comprehensive CLI Guide** (`social_cli/GUIDE.md`)
  - Installation instructions for all platforms
  - Platform setup guides with credential requirements
  - 2+ usage examples for each platform (x, facebook, instagram, linkedin, youtube, bluesky, threads)
  - Configuration methods documentation (CLI options, environment variables, JSON config, .env files)
  - Templating engine usage examples
  - Troubleshooting section for common issues
  - Advanced usage patterns (batch processing, cron jobs, CI/CD integration, multi-platform posting)
  - Best practices and security guidelines
  
- **Unit Tests** (`social_cli/test_cli.py`)
  - Tests for all CLI commands (help, version, platform commands)
  - Tests for option-to-environment-variable mapping
  - Tests for common options across all commands
  - Integration tests with mocked API calls

### Updated

- Root README.md to feature the new CLI tool prominently at the top
- Repository now serves as both GitHub Actions and a CLI tool package

### Benefits

- **Unified Interface**: Single `social` command for all platforms
- **Ease of Use**: Post from terminal with simple commands
- **Automation Ready**: Use in shell scripts, cron jobs, or CI/CD pipelines
- **Consistent Experience**: Same options and patterns across all platforms
- **No GitHub Required**: Use locally without GitHub Actions
- **Flexible Configuration**: Multiple ways to provide credentials and parameters
- **Full Feature Support**: All templating, dry-run, and media features available

## [1.11.0] - 2026-01-02

### Added

- **JSON Configuration File Support** for all post-to-XYZ actions
  - Load parameters from a JSON configuration file (`input.json` by default)
  - Custom file path via `INPUT_FILE` environment variable
  - Support for both absolute and relative file paths
  - Automatic fallback if JSON file doesn't exist
  - Environment variables take precedence over JSON config values
  - Added `load_json_config()` function in `social_media_utils.py`
  - Updated `get_required_env_var()` and `get_optional_env_var()` to check JSON config
  - Updated `dry_run_guard()` to support JSON config for DRY_RUN parameter
  - **Automatic type conversion** for JSON values to string format:
    - Lists/Arrays converted to comma-separated strings (e.g., `["a", "b"]` → `"a,b"`)
    - Booleans converted to lowercase strings (e.g., `true` → `"true"`, `false` → `"false"`)
    - Numbers converted to strings (e.g., `42` → `"42"`)
    - Null converted to empty string
  - Comprehensive unit tests (`test_json_config_loading.py`, `test_json_value_conversion.py`)
  - Integration tests for all post-to-XYZ scripts (`test_json_config_integration.py`)
  - Documentation in README.md with examples and best practices

### Benefits

- Simplified local development and testing with JSON config files
- Easier management of multiple configurations for different environments
- Better organization of complex parameter sets
- Natural JSON syntax support (use native types like arrays, booleans, numbers)
- Maintains backward compatibility with environment variables and `.env` files
- Clear precedence: Environment Variables > JSON Config > .env File > Defaults

### Fixed

- JSON values are now automatically converted to strings to match environment variable behavior
- Resolves errors when using lists, booleans, or numbers in JSON config (e.g., `'list' object has no attribute 'split'`)

### Updated

- Root README.md to document JSON configuration feature and automatic type conversion
- 00-PROMPTS.MD to mark v1.11.0 requirement as completed

## [1.10.0] - 2025-12-29

### Added

- **Post to YouTube Action** (`post-to-youtube/`)
  - Complete YouTube video upload support using YouTube Data API v3
  - Support for video uploads from local files or remote URLs
  - Full video metadata support (title, description, tags, category)
  - Privacy settings (public, private, unlisted)
  - Scheduled video publishing with ISO 8601 format
  - Custom thumbnail upload support
  - Automatic playlist addition
  - Video settings support:
    - Made for kids flag
    - Embeddable flag
    - License type (YouTube or Creative Commons)
    - Public stats viewable flag
  - Full templating engine support for dynamic content
  - Dry-run mode for testing without uploading
  - Detailed logging with configurable log levels
  - Service account and API key authentication
  - Unit tests covering YouTube API integration (`test_post_to_youtube.py`)
  - Comprehensive documentation with setup instructions and examples
  - Compatible with all common features:
    - Remote media file download (videos up to 500MB)
    - Environment variable templating
    - JSON API templating with pipe operations
    - Built-in date/time placeholders
    - Case transformation operations
    - Length operations
    - List operations (prefix, join, random, attr)

### Updated

- Root README.md to include YouTube action in:
  - Available Actions section
  - Repository Structure
  - Prerequisites by Platform table
  - Rate Limits section
- 00-PROMPTS.MD to mark v1.10.0 requirement as completed

### Dependencies

- **YouTube Action**: python-dotenv, requests>=2.31.0, jsonpath-ng, google-api-python-client>=2.100.0, google-auth>=2.23.0, google-auth-oauthlib>=1.1.0, google-auth-httplib2>=0.1.1

## [1.9.0] - 2025-12-07

### Added

- **Post to LinkedIn Action** (`post-to-linkedin/`)
  - Complete LinkedIn posting support using LinkedIn API v2
  - Support for text posts up to 3000 characters
  - Image media attachment support (multiple images supported)
  - Link attachment support with automatic preview
  - Full templating engine support for dynamic content
  - Dry-run mode for testing without posting
  - Detailed logging with configurable log levels
  - OAuth 2.0 authentication support
  - Unit tests covering LinkedIn API integration (`test_post_to_linkedin.py`)
  - Comprehensive documentation with setup instructions and examples
  - Support for both personal and organization posts via author URN
  - Compatible with all common features:
    - Remote media file download
    - Environment variable templating
    - JSON API templating with pipe operations
    - Built-in date/time placeholders
    - Case transformation operations
    - Length operations
    - List operations (prefix, join, random, attr)

### Updated

- Root README.md to include LinkedIn action in:
  - Available Actions section
  - Repository Structure
  - Prerequisites by Platform table
  - Rate Limits section
- 00-PROMPTS.MD to mark v1.9.0 requirement as completed

### Dependencies

- **LinkedIn Action**: python-dotenv, requests>=2.31.0, jsonpath-ng

## [1.4.0] - 2025-11-12

### Added

- New pipeline operations for the templating engine:
  - `random()` - selects a random element from a list (throws error if list is null or empty)
  - `attr(name)` - extracts a named attribute from a JSON object (throws error if object is null or attribute doesn't exist)
- Unit tests covering the new operations (`test_templating_utils_random_attr.py`)
- Documentation updates in 00-PROMPTS.MD marking the feature as completed

## [1.3.0] - 2025-01-28

### Added

- Length operations for the templating engine, supporting:
  - `max_length(int, suffix?)` - limits string length with optional suffix
  - `each:max_length(int, suffix?)` - applies max_length to each item in a list
  - `join_while(separator, max_length)` - joins items until maximum length is reached
- Word-boundary aware truncation for better text formatting
- Unit tests covering all length operations (`test_templating_utils_length_operations.py`)
- Documentation updates across all action READMEs and the root README to explain the new length operations

## [1.2.0] - 2025-09-28

### Added

- Case transformation operations for the templating engine, supporting:
  - `each:case_title()` - converts to Title Case
  - `each:case_sentence()` - converts to Sentence case  
  - `each:case_upper()` - converts to UPPERCASE
  - `each:case_lower()` - converts to lowercase
  - `each:case_pascal()` - converts to PascalCase
  - `each:case_kebab()` - converts to kebab-case
  - `each:case_snake()` - converts to snake_case
- Unit tests covering all case transformation operations (`test_templating_utils_case_operations.py`).
- Documentation updates across all action READMEs and the root README to explain the new case transformation capabilities.

## [1.1.0] - 2025-09-28

### Added

- Pipeline list operations for the templating engine, supporting `each:prefix(str)` and `join(str)` inside template expressions.
- Unit tests covering the new templating operations (`test_templating_utils_json.py`).
- Documentation updates across all action READMEs and the root README to explain the new templating capabilities.

## [1.0.0] - 2025-01-06

### Added

#### GitHub Actions for Social Media Posting
- **Post to X (Twitter) Action** (`post-to-x/`)
  - Support for text posts up to 280 characters
  - Media attachment support (images and videos)
  - Uses X API v2 with OAuth 1.0a authentication
  - Built with Tweepy library
  - Comprehensive error handling and logging

- **Post to Facebook Page Action** (`post-to-facebook/`)
  - Support for text posts with no strict character limit
  - Media attachment support (images and videos)
  - Link attachment support
  - Uses Facebook Graph API
  - Built with Facebook SDK for Python
  - Handles both single media and multiple media files

- **Post to Instagram Action** (`post-to-instagram/`)
  - Support for image and video posts with captions (up to 2200 characters)
  - Strict image requirements validation (aspect ratio, resolution)
  - Requires publicly accessible media URLs
  - Uses Instagram Graph API
  - Built with Pillow for image validation

- **Post to Threads Action** (`post-to-threads/`)
  - Support for text posts up to 500 characters
  - Media attachment support via URLs
  - Link attachment support
  - Uses Threads API
  - Two-step posting process (create container, then publish)

#### Common Utilities (`common/`)
- `social_media_utils.py`: Shared functionality across all actions
  - Logging setup with configurable levels
  - Environment variable handling (required/optional)
  - Content validation with character limits
  - Consistent error handling
  - Media file parsing and validation
  - Success logging with post IDs

#### Documentation
- Individual README.md files for each action with:
  - Feature descriptions
  - Prerequisites and setup instructions
  - Usage examples
  - Input/output specifications
  - Security best practices
  - Troubleshooting guides
  - API requirements and limitations

- Main repository README.md with:
  - Overview of all available actions
  - Quick start guide
  - Example workflows
  - Security best practices
  - Repository structure
  - Contributing guidelines

#### Configuration Files
- `action.yml` files for each GitHub Action with proper metadata
- `requirements.txt` files specifying Python dependencies
- Proper branding and descriptions for GitHub Actions marketplace

### Security Features
- All API credentials handled via GitHub secrets
- No hardcoded credentials in any files
- Input validation to prevent injection attacks
- Secure environment variable handling

### Technical Features
- Python 3.11 compatibility
- Composite GitHub Actions for easy integration
- Consistent output format (post-id and post-url)
- Configurable logging levels
- Comprehensive error handling
- Rate limiting awareness

### Dependencies
- **X Action**: tweepy>=4.14.0, requests>=2.31.0
- **Facebook Action**: facebook-sdk>=3.1.0, requests>=2.31.0
- **Instagram Action**: requests>=2.31.0, pillow>=10.0.0
- **Threads Action**: requests>=2.31.0

### Platform Support
- X (Twitter) API v2
- Facebook Graph API v3.1
- Instagram Graph API
- Threads API (Meta)

### Known Limitations
- Instagram and Threads require publicly accessible media URLs (no local file support)
- X has 280 character limit for posts
- Threads has 500 character limit for posts
- Instagram has strict image/video requirements
- All platforms subject to their respective rate limits

---

## Format

This changelog follows the principles of [Keep a Changelog](https://keepachangelog.com/):

- **Added** for new features
- **Changed** for changes in existing functionality
- **Deprecated** for soon-to-be removed features
- **Removed** for now removed features
- **Fixed** for any bug fixes
- **Security** for vulnerability fixes
