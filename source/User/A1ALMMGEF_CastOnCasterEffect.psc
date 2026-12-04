Scriptname A1ALMMGEF_CastOnCasterEffect extends ActiveMagicEffect
{CLM 2.2 Ghostin': an effect on a weapon's target that casts SpellToCast on the attacker instead (a weapon's
enchantment can only reach whoever was hit).}

Spell Property SpellToCast const auto mandatory

Event OnEffectStart(Actor akTarget, Actor akCaster)
	if (akCaster)
		SpellToCast.Cast(akCaster, akCaster)
		Log("cast " + SpellToCast + " on " + akCaster)
	endif
EndEvent

; testing traces for the debug recorder (debug/build_recorder.py); release builds strip them with their calls
Function Log(string asText) DebugOnly
	Debug.TraceUser("CLM", GetBaseObject() + " on " + GetTargetActor() + ": " + asText)
EndFunction
