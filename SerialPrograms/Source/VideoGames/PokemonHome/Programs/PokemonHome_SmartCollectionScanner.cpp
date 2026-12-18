/*  Smart Collection Scanner (read-only)
 *
 *  From: https://github.com/PokemonAutomation/
 *
 */

#include "Common/Cpp/Exceptions.h"
#include "CommonFramework/Notifications/ProgramNotifications.h"
#include "CommonFramework/VideoPipeline/VideoFeed.h"
#include "CommonTools/StartupChecks/StartProgramChecks.h"
#include "Pokemon/Pokemon_Strings.h"
#include "VideoGames/PokemonHome/Inference/PokemonHome_BoxViewDetector.h"
#include "PokemonHome_BoxNavigation.h"
#include "PokemonHome_BoxNavigator.h"
#include "PokemonHome_SmartCollectionScanner.h"

namespace PokemonAutomation{
namespace NintendoSwitch{
namespace PokemonHome{
using namespace Pokemon;

SmartCollectionScanner_Descriptor::SmartCollectionScanner_Descriptor()
    : SingleSwitchProgramDescriptor(
        "PokemonHome:SmartCollectionScanner",
        STRING_POKEMON + " Home", "Smart Collection Scanner (Read Only)",
        "",
        "Scan English HOME summaries and IV Judge labels. No Pokemon are rearranged.",
        PanelQualityStanding::THIRD_PARTY_UNVETTED,
        ProgramControllerClass::StandardController_RequiresPrecision,
        FeedbackType::REQUIRED,
        AllowCommandsWhenRunning::DISABLE_COMMANDS
    )
{}

SmartCollectionScanner::SmartCollectionScanner()
    : BOX_NUMBER(
        "<b>Number of Boxes to Scan:</b><br>Start with one box. English HOME Premium Judge required.",
        LockMode::LOCK_WHILE_RUNNING,
        1, 1, MAX_HOME_BOXES
    )
    , OUTPUT_FILE(
        false,
        "<b>Output File:</b><br>Base name for the JSON snapshot. The first and last HOME box numbers are appended.",
        LockMode::LOCK_WHILE_RUNNING,
        "smart_collection",
        "smart_collection"
    )
    , NOTIFICATIONS({&NOTIFICATION_PROGRAM_FINISH})
{
    PA_ADD_OPTION(BOX_NUMBER);
    PA_ADD_OPTION(OUTPUT_FILE);
    PA_ADD_OPTION(NOTIFICATIONS);
}

void SmartCollectionScanner::program(SingleSwitchProgramEnvironment& env, ProControllerContext& context){
    StartProgramChecks::check_performance_class_wired_or_wireless(context);
    // Require the box grid, red normal cursor and an empty hand before sending inputs.
    const VideoSnapshot screen = env.console.video().snapshot();
    BoxViewDetector box_view;
    const auto selection = screen ? SelectionArrowDetector().detect(screen) : std::nullopt;
    if (!screen || !box_view.detect(screen, false) || !selection || selection->is_hand
        || selection->mode != BoxSelectionMode::Normal || selection->location != BoxSelectionLocation::Grid
    ){
        throw UserSetupError(env.logger(), "Open the HOME box grid with the normal red cursor and no Pokemon held before starting.");
    }
    const BoxNumber start = read_current_box(env, context);
    const size_t first_box = start.number - 1;
    const size_t box_count = BOX_NUMBER;
    if (box_count > start.capacity - first_box){
        throw UserSetupError(env.logger(), "The selected range extends beyond the last available HOME box.");
    }

    const std::vector<SortingRule> preferences{{SortingRuleType::NationalDexNo, false}};
    const auto boxes = scan_box_range(
        env, context, first_box, box_count, preferences, Language::None, Language::English, true
    );
    const std::string base = OUTPUT_FILE;
    const std::string filename = base + "-box-" + std::to_string(first_box + 1)
        + "-to-" + std::to_string(first_box + box_count) + ".json";
    save_boxes_data_to_json(boxes, filename);
    env.log_info("Read-only HOME snapshot saved: " + filename);
    send_program_finished_notification(env, NOTIFICATION_PROGRAM_FINISH);
}

}
}
}
