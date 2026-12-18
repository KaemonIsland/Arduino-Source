/*  Smart Collection Scanner (read-only)
 *
 *  From: https://github.com/PokemonAutomation/
 *
 */

#ifndef PokemonAutomation_PokemonHome_SmartCollectionScanner_H
#define PokemonAutomation_PokemonHome_SmartCollectionScanner_H

#include "Common/Cpp/Options/SimpleIntegerOption.h"
#include "Common/Cpp/Options/StringOption.h"
#include "CommonFramework/Notifications/EventNotificationsTable.h"
#include "NintendoSwitch/NintendoSwitch_SingleSwitchProgram.h"

namespace PokemonAutomation{
namespace NintendoSwitch{
namespace PokemonHome{

class SmartCollectionScanner_Descriptor : public SingleSwitchProgramDescriptor{
public:
    SmartCollectionScanner_Descriptor();
};

class SmartCollectionScanner : public SingleSwitchProgramInstance{
public:
    using Descriptor = SmartCollectionScanner_Descriptor;
    SmartCollectionScanner();

    virtual void program(SingleSwitchProgramEnvironment& env, ProControllerContext& context) override;

private:
    SimpleIntegerOption<uint16_t> BOX_NUMBER;
    StringOption OUTPUT_FILE;
    EventNotificationsOption NOTIFICATIONS;
};

}
}
}
#endif
