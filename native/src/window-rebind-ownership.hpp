#pragma once

#include <cstdint>
#include <functional>
#include <string>

namespace dcc_mcp_obs {

enum class RebindOwnership {
	Match,
	StaleIdentity,
	Mismatch,
};

inline const char *rebind_ownership_detail(RebindOwnership ownership)
{
	switch (ownership) {
	case RebindOwnership::Match:
		return "";
	case RebindOwnership::StaleIdentity:
		return "stale_persisted_identity";
	case RebindOwnership::Mismatch:
		return "target_identity_mismatch";
	}
	return "";
}

inline const char *rebind_error_code(RebindOwnership ownership)
{
	return ownership == RebindOwnership::StaleIdentity ? "OBS_WINDOW_STALE_IDENTITY" : "OBS_WINDOW_REBIND_MISMATCH";
}

// Minimal read-only view of OBS source settings needed to classify rebind ownership.
struct WindowRebindSettings {
	std::string binding_schema;
	int64_t stored_process_id = 0;
	int64_t stored_process_created = 0;
	int64_t stored_window_handle = 0;
	std::string stored_window_title;
	std::string stored_window_class;
	std::string stored_executable;
	std::string stored_selector;
};

struct WindowRebindExpected {
	uint32_t process_id = 0;
	uint64_t window_handle = 0;
	std::string window_title;
};

struct WindowRebindActual {
	std::string window_class;
	std::string executable;
};

inline std::string encode_window_rebind_component(const std::string &value)
{
	std::string encoded;
	encoded.reserve(value.size());
	for (const char character : value) {
		if (character == '#')
			encoded += "#22";
		else if (character == ':')
			encoded += "#3A";
		else
			encoded += character;
	}
	return encoded;
}

inline std::string encode_window_rebind_selector(const std::string &title, const std::string &window_class,
						 const std::string &executable)
{
	return encode_window_rebind_component(title) + ":" + encode_window_rebind_component(window_class) + ":" +
	       encode_window_rebind_component(executable);
}

enum class RebindProcessState {
	Exited,
	Alive,
	Ambiguous,
};

using RebindProcessProbe = std::function<RebindProcessState()>;

// The caller's expected identity may be a stale snapshot of the persisted old
// window (for example after the Python bridge refreshed candidate discovery).
// A restart request therefore only needs to relate to the persisted predecessor
// through one of those identity fields; a completely unrelated expected snapshot
// cannot authorize replacing the persisted binding.
inline bool expected_relates_to_persisted_binding(const WindowRebindSettings &settings,
						  const WindowRebindExpected &expected)
{
	return (expected.process_id != 0 && settings.stored_process_id == static_cast<int64_t>(expected.process_id)) ||
	       (expected.window_handle != 0 &&
		settings.stored_window_handle == static_cast<int64_t>(expected.window_handle)) ||
	       (!expected.window_title.empty() && settings.stored_window_title == expected.window_title);
}

// Classify the persisted binding against the caller's expected identity and the
// live window. Exact matches are accepted without probing the old process; only
// restart candidates related to the persisted predecessor invoke the
// platform-specific liveness probe. Any failure other than a confirmed exit
// must fail closed.
inline RebindOwnership classify_rebind_ownership(const WindowRebindSettings &settings,
						 const WindowRebindExpected &expected, const WindowRebindActual &actual,
						 const RebindProcessProbe &probe_process)
{
	if (settings.binding_schema != "windows-window-v1" || settings.stored_process_created <= 0 ||
	    settings.stored_process_id <= 0 || settings.stored_window_handle <= 0 ||
	    settings.stored_window_class.empty() || settings.stored_executable.empty() ||
	    settings.stored_selector.empty())
		return RebindOwnership::Mismatch;

	if (actual.executable.empty() || settings.stored_executable.size() != actual.executable.size())
		return RebindOwnership::Mismatch;
	for (size_t i = 0; i < settings.stored_executable.size(); ++i) {
		const char lhs = settings.stored_executable[i];
		const char rhs = actual.executable[i];
		const char lhs_lower = lhs >= 'A' && lhs <= 'Z' ? static_cast<char>(lhs - 'A' + 'a') : lhs;
		const char rhs_lower = rhs >= 'A' && rhs <= 'Z' ? static_cast<char>(rhs - 'A' + 'a') : rhs;
		if (lhs_lower != rhs_lower)
			return RebindOwnership::Mismatch;
	}

	const bool same_pid = settings.stored_process_id == static_cast<int64_t>(expected.process_id);
	const bool same_handle = settings.stored_window_handle == static_cast<int64_t>(expected.window_handle);
	const bool same_title = settings.stored_window_title == expected.window_title;
	const bool same_class = settings.stored_window_class == actual.window_class;
	const bool same_selector = settings.stored_selector ==
				   encode_window_rebind_selector(expected.window_title, settings.stored_window_class,
								 settings.stored_executable);
	if (same_pid && same_handle && same_title && same_class && same_selector)
		return RebindOwnership::Match;

	// A legitimate restart keeps the same executable and class while the old
	// window named by the persisted selector is gone. The expected identity
	// must still point to that persisted predecessor (by PID, HWND, or title),
	// and any ambiguous or still-live old process fails closed.
	const bool selector_names_persisted_old_window = settings.stored_selector ==
							 encode_window_rebind_selector(settings.stored_window_title,
										       settings.stored_window_class,
										       settings.stored_executable);
	if (!same_class || !selector_names_persisted_old_window ||
	    !expected_relates_to_persisted_binding(settings, expected))
		return RebindOwnership::Mismatch;
	if (!probe_process || probe_process() != RebindProcessState::Exited)
		return RebindOwnership::Mismatch;
	return RebindOwnership::StaleIdentity;
}

} // namespace dcc_mcp_obs
