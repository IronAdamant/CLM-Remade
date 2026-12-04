Scriptname A1ALMMGEF_OnConsumeEffect extends ActiveMagicEffect
{CLM 2.2 Snack-Powered: on the wearer. Eating or drinking anything with ItemKeyword gives SelfAbility for
AbilitySeconds; another one restarts the time.}

Keyword Property ItemKeyword             const auto mandatory
Spell   Property SelfAbility             const auto mandatory
float   Property AbilitySeconds = 30.0   const auto
int              TimerID        = 1      const
Actor Owner

Event OnEffectStart(Actor akTarget, Actor akCaster)
	Owner = akTarget
	RegisterForRemoteEvent(akTarget, "OnItemEquipped")
EndEvent

Event OnEffectFinish(Actor akTarget, Actor akCaster)
	UnregisterForRemoteEvent(akTarget, "OnItemEquipped")
	CancelTimer(TimerID)
	akTarget.RemoveSpell(SelfAbility)
EndEvent

Event Actor.OnItemEquipped(Actor akSender, Form akBaseObject, ObjectReference akReference)
	if (akBaseObject && akBaseObject.HasKeyword(ItemKeyword))
		akSender.AddSpell(SelfAbility, false)
		StartTimer(AbilitySeconds, TimerID)
		Log("consumed " + akBaseObject + ": " + SelfAbility + " for " + AbilitySeconds + " s")
	endif
EndEvent

Event OnTimer(int aiTimerID)
	if (aiTimerID == TimerID)
		Actor who = GetTargetActor()
		if (!who)
			who = Owner
		endif
		if (who)
			who.RemoveSpell(SelfAbility)
		endif
	endif
EndEvent

; testing traces for the debug recorder (debug/build_recorder.py); release builds strip them with their calls
Function Log(string asText) DebugOnly
	Debug.TraceUser("CLM", GetBaseObject() + " on " + GetTargetActor() + ": " + asText)
EndFunction
