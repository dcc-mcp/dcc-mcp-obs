#include "../src/window-rebind-ownership.hpp"

#include <cstring>
#include <string>

#define CHECK(condition)                                                                                               \
	do {                                                                                                           \
		if (!(condition))                                                                                      \
			return 1;                                                                                      \
	} while (false)

using dcc_mcp_obs::RebindOwnership;
using dcc_mcp_obs::RebindProcessProbe;
using dcc_mcp_obs::RebindProcessState;
using dcc_mcp_obs::WindowRebindActual;
using dcc_mcp_obs::WindowRebindExpected;
using dcc_mcp_obs::WindowRebindSettings;

namespace {

WindowRebindSettings persisted_settings()
{
	WindowRebindSettings settings;
	settings.binding_schema = "windows-window-v1";
	settings.stored_process_id = 100;
	settings.stored_process_created = 132000000000000000ULL;
	settings.stored_window_handle = 200;
	settings.stored_window_title = "Old Title";
	settings.stored_window_class = "UnrealWindow";
	settings.stored_executable = "Wukong.exe";
	settings.stored_selector =
		dcc_mcp_obs::encode_window_rebind_selector("Old Title", "UnrealWindow", "Wukong.exe");
	return settings;
}

WindowRebindExpected restarted_expected()
{
	return WindowRebindExpected{100, 400, "New Title"};
}

WindowRebindActual matching_actual()
{
	return WindowRebindActual{"UnrealWindow", "Wukong.exe"};
}

RebindProcessProbe fixed_probe(RebindProcessState state, int *calls = nullptr)
{
	return [state, calls]() {
		if (calls != nullptr)
			++*calls;
		return state;
	};
}

} // namespace

int main()
{
	const auto settings = persisted_settings();
	const auto expected = restarted_expected();
	const auto actual = matching_actual();
	using dcc_mcp_obs::classify_rebind_ownership;

	// Exact match, including class and selector validation, without probing the old process.
	int probe_calls = 0;
	const WindowRebindExpected same_expected{100, 200, "Old Title"};
	CHECK(classify_rebind_ownership(settings, same_expected, actual,
					fixed_probe(RebindProcessState::Ambiguous, &probe_calls)) ==
	      RebindOwnership::Match);
	CHECK(probe_calls == 0);
	CHECK(std::strcmp(dcc_mcp_obs::rebind_ownership_detail(RebindOwnership::Match), "") == 0);

	// Genuine restart with new PID/HWND/title and old process exited.
	CHECK(classify_rebind_ownership(settings, expected, actual,
					fixed_probe(RebindProcessState::Exited, &probe_calls)) ==
	      RebindOwnership::StaleIdentity);
	CHECK(probe_calls == 1);
	CHECK(std::strcmp(dcc_mcp_obs::rebind_error_code(RebindOwnership::StaleIdentity),
			  "OBS_WINDOW_STALE_IDENTITY") == 0);
	CHECK(std::strcmp(dcc_mcp_obs::rebind_ownership_detail(RebindOwnership::StaleIdentity),
			  "stale_persisted_identity") == 0);

	// Ambiguous process probes (OpenProcess or GetExitCodeProcess failure) and
	// a still-live old process (including Windows PID reuse) must fail closed.
	CHECK(classify_rebind_ownership(settings, expected, actual, fixed_probe(RebindProcessState::Ambiguous)) ==
	      RebindOwnership::Mismatch);
	CHECK(classify_rebind_ownership(settings, expected, actual, fixed_probe(RebindProcessState::Alive)) ==
	      RebindOwnership::Mismatch);
	CHECK(std::strcmp(dcc_mcp_obs::rebind_error_code(RebindOwnership::Mismatch), "OBS_WINDOW_REBIND_MISMATCH") ==
	      0);
	CHECK(std::strcmp(dcc_mcp_obs::rebind_ownership_detail(RebindOwnership::Mismatch),
			  "target_identity_mismatch") == 0);

	// Missing or corrupt persisted metadata cannot authorize a restart; no probe runs.
	probe_calls = 0;
	WindowRebindSettings invalid_schema = settings;
	invalid_schema.binding_schema = "unknown-schema";
	CHECK(classify_rebind_ownership(invalid_schema, expected, actual,
					fixed_probe(RebindProcessState::Exited, &probe_calls)) ==
	      RebindOwnership::Mismatch);
	WindowRebindSettings invalid_created = settings;
	invalid_created.stored_process_created = 0;
	CHECK(classify_rebind_ownership(invalid_created, expected, actual,
					fixed_probe(RebindProcessState::Exited, &probe_calls)) ==
	      RebindOwnership::Mismatch);
	WindowRebindSettings invalid_selector = settings;
	invalid_selector.stored_selector = "Other Title:UnrealWindow:Wukong.exe";
	CHECK(classify_rebind_ownership(invalid_selector, same_expected, actual,
					fixed_probe(RebindProcessState::Alive, &probe_calls)) ==
	      RebindOwnership::Mismatch);
	CHECK(probe_calls == 0);

	// Case-insensitive executable comparison on Windows.
	WindowRebindSettings mixed_case_executable = settings;
	mixed_case_executable.stored_executable = "wukong.EXE";
	mixed_case_executable.stored_selector =
		dcc_mcp_obs::encode_window_rebind_selector("Old Title", "UnrealWindow", "wukong.EXE");
	CHECK(classify_rebind_ownership(mixed_case_executable, expected, actual,
					fixed_probe(RebindProcessState::Exited)) == RebindOwnership::StaleIdentity);

	// Different executable or window class is a genuine target mismatch.
	CHECK(classify_rebind_ownership(settings, expected, WindowRebindActual{"UnrealWindow", "Other.exe"},
					fixed_probe(RebindProcessState::Exited)) == RebindOwnership::Mismatch);
	CHECK(classify_rebind_ownership(settings, expected, WindowRebindActual{"OtherClass", "Wukong.exe"},
					fixed_probe(RebindProcessState::Exited)) == RebindOwnership::Mismatch);
	CHECK(classify_rebind_ownership(settings, same_expected, WindowRebindActual{"OtherClass", "Wukong.exe"},
					fixed_probe(RebindProcessState::Alive)) == RebindOwnership::Mismatch);

	// Selector encoding handles reserved ':' and '#' characters in titles.
	WindowRebindSettings encoded = settings;
	encoded.stored_window_title = "A:B#C";
	encoded.stored_selector = dcc_mcp_obs::encode_window_rebind_selector("A:B#C", "UnrealWindow", "Wukong.exe");
	const WindowRebindExpected encoded_expected{100, 400, "New Title"};
	CHECK(classify_rebind_ownership(encoded, encoded_expected, actual, fixed_probe(RebindProcessState::Exited)) ==
	      RebindOwnership::StaleIdentity);
	WindowRebindSettings wrong_encoded = encoded;
	wrong_encoded.stored_selector = "A:B#C:UnrealWindow:Wukong.exe";
	CHECK(classify_rebind_ownership(wrong_encoded, encoded_expected, actual,
					fixed_probe(RebindProcessState::Exited)) == RebindOwnership::Mismatch);

	// The caller's expected identity may be a stale snapshot of the persisted
	// predecessor: relating by old PID, old HWND, or old title all authorize
	// checking the old process liveness; a completely unrelated expected
	// identity cannot replace the persisted binding.
	probe_calls = 0;
	CHECK(classify_rebind_ownership(settings, WindowRebindExpected{100, 999, "New Title"}, actual,
					fixed_probe(RebindProcessState::Exited, &probe_calls)) ==
	      RebindOwnership::StaleIdentity);
	CHECK(classify_rebind_ownership(settings, WindowRebindExpected{900, 200, "New Title"}, actual,
					fixed_probe(RebindProcessState::Exited, &probe_calls)) ==
	      RebindOwnership::StaleIdentity);
	CHECK(classify_rebind_ownership(settings, WindowRebindExpected{900, 999, "Old Title"}, actual,
					fixed_probe(RebindProcessState::Exited, &probe_calls)) ==
	      RebindOwnership::StaleIdentity);
	CHECK(probe_calls == 3);
	CHECK(classify_rebind_ownership(settings, WindowRebindExpected{100, 999, "New Title"}, actual,
					fixed_probe(RebindProcessState::Alive)) == RebindOwnership::Mismatch);

	const WindowRebindExpected drifted_expected{900, 999, "Unrelated Title"};
	probe_calls = 0;
	CHECK(classify_rebind_ownership(settings, drifted_expected, actual,
					fixed_probe(RebindProcessState::Exited, &probe_calls)) ==
	      RebindOwnership::Mismatch);
	CHECK(probe_calls == 0);
	CHECK(classify_rebind_ownership(settings, drifted_expected, actual, fixed_probe(RebindProcessState::Alive)) ==
	      RebindOwnership::Mismatch);

	// A missing probe callback must fail closed without an exact match.
	CHECK(classify_rebind_ownership(settings, expected, actual, RebindProcessProbe{}) == RebindOwnership::Mismatch);
	CHECK(classify_rebind_ownership(settings, same_expected, actual, RebindProcessProbe{}) ==
	      RebindOwnership::Match);

	return 0;
}
