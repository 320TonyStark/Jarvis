using UnrealBuildTool;
using System.Collections.Generic;

public class EpicGameTarget : TargetRules
{
    public EpicGameTarget(TargetInfo Target) : base(Target)
    {
        Type = TargetType.Game;
        DefaultBuildSettings = BuildSettingsVersion.V5;
        ExtraModuleNames.Add("EpicGame");
    }
}
