# Connector map — @designsby.vishu
Inspected 17 December 2026, against the live connectors. Nothing was published, replied to or deleted.

## Summary
| Connector | State |
|---|---|
| Windsor.ai | Connected to `designsby.vishu` (account id `17841454613368191`). Trial plan. Read access tested. Write actions discovered, not executed. **Primary connector.** |
| PostFast | OAuth works (`list_workspaces` succeeded) but `list_accounts` and `list_posts` return `subscription.required`. **Unusable until a plan is bought.** |
| Dedicated Instagram connector | None. Instagram is reached through Windsor. |
| Figma | Connected (View seat, Starter). Not needed for the pipeline. |

## Capabilities
Status: **Tested** = a real call returned a valid response. **Available** = the tool and its schema exist, not executed. 

| Capability | Tool (Windsor MCP) | Status |
|---|---|---|
| Authentication | OAuth here; `Authorization: Bearer <API key>` for headless use (per Windsor docs) | OAuth tested; API key untested |
| Account access | `get_connectors`, `get_data` user fields | Tested |
| Media upload | `upload_image` (interactive file picker, links last 30 min) | Available; unsuitable for unattended jobs, so the system uses public HTTPS URLs |
| Image publishing | `execute_action` → `create_image_post` (JPEG, ≤8 MB, 4:5–1.91:1) | Available |
| Carousel publishing | `execute_action` → `create_carousel_post` (2–10 items) | Available |
| Reel publishing | `execute_action` → `create_video_post` (MP4/MOV, 3 s–15 min) | Available |
| Stories | `execute_action` → `create_story` | Available, not used |
| Scheduling | **Does not exist.** Publishes immediately | Implemented in this project |
| Publishing status | `get_data`: `media_id`, `media_permalink`, `media_caption` | Fields exist; no posts yet to return |
| Comment retrieval | `get_data`: `comment_*` fields | Query succeeded, 0 rows (no posts yet) |
| Comment replies | `execute_action` → `reply_to_comment` | Available; may need comment permission on reconnect |
| Hide / unhide / delete comment | `hide_comment`, `unhide_comment`, `delete_comment` | Available, deliberately not used |
| Delete a post | `delete_media` | Available, deliberately not used |
| DMs | `reply_to_message`, Messages fields | Available, deliberately not used or read |
| Account analytics | `views`, `likes`, `comments`, `saves`, `shares`, `accounts_engaged`, `total_interactions`, `reach_1d` | Tested (all currently 0) |
| Post analytics | `media_reach`, `media_saved`, `media_shares`, `media_views`, reel watch time | Fields exist; no posts yet |
| Impressions | Meta now reports `views`; legacy `impressions` fields also listed | `views` tested |
| Follower count | `followers_count` | Tested (1) |
| Follower growth | `follower_count_1d` | Returns null: Instagram needs 100+ followers |
| Profile visits | `profile_views_1d` | Query succeeded, no rows |
| Follower insights | `audience_*` age, gender, city, country | Fields exist; no usable data at 1 follower |

## Account baseline
1 follower, 64 following, 0 posts, 0 reach over the last 28 days.

## Limits found
- Windsor's trial returns only the last 30 days of history (older queries were refused). This also limits comment monitoring to posts from that window.
- PostFast's server requires a human `approve_posts` call for every post, so even with a plan it is a poor fit for fully automatic posting.
