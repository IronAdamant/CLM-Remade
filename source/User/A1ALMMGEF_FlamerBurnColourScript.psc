Scriptname A1ALMMGEF_FlamerBurnColourScript extends ActiveMagicEffect
{CLM 2.3: on the coloured burns of Scorchin', Meltin' and Infernal (and their burning floor fires). In testing, real
NPCs still showed the base game's orange body flames next to the coloured ones, while no base-game magic effect was
seen on them. Whatever plays them, this stops the base game's orange flame shaders on the burning target while the
coloured burn lasts. The base game's records are not changed.}

EffectShader[] Property OrangeShaders Auto Const Mandatory
{FireHitFXS, FireHazardFXS and CritFireFXS: the base game's orange flames on burning actors}
float Property Every = 0.25 AutoReadOnly
{Seconds between checks while the burn lasts (a base-game shader can start after this effect does)}

Event OnEffectStart(Actor akTarget, Actor akCaster)
	StopOrange(akTarget)
	StartTimer(Every)
EndEvent

Event OnTimer(int aiTimerID)
	Actor target = GetTargetActor()
	If target
		StopOrange(target)
		StartTimer(Every)
	EndIf
EndEvent

Function StopOrange(Actor akTarget)
	int i = 0
	While akTarget && i < OrangeShaders.Length
		OrangeShaders[i].Stop(akTarget)
		i += 1
	EndWhile
EndFunction
