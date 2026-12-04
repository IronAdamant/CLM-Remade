Scriptname A1ALMMGEF_FractureEffect extends ActiveMagicEffect
{CLM 2.2 Fracturin': on a target that was hit (every hit: the enchantment has no conditions). Just after the hit it
looks at the target's limbs, and if one has become crippled since the last look, Blast goes off at the target. Which
limbs were crippled at the last look is kept on the target itself, in Crippled (an actor value of CLM's own, 0 by
default, one bit per limb), so a limb bursts once, and again only after it has healed. The first build watched the
target from one long effect that the enchantment gave only to a target without it; that condition is checked again
while the effect lasts, which seems to end it (2026-12 review).}

ActorValue[] Property Limbs    const auto mandatory
Explosion    Property Blast    const auto mandatory
ActorValue   Property Crippled const auto mandatory

Event OnEffectStart(Actor akTarget, Actor akCaster)
	if (!akTarget)
		return
	endif
	Utility.Wait(0.1)        ; let the hit's limb damage land
	int known = akTarget.GetValue(Crippled) as int
	int now = 0
	int fresh = 0
	int bit = 1
	int i = 0
	while (i < Limbs.Length)
		if (akTarget.GetValue(Limbs[i]) <= 0.0)
			now += bit
			if ((known / bit) % 2 == 0)
				fresh += 1
			endif
		endif
		bit *= 2
		i += 1
	endwhile
	if (now != known)
		akTarget.SetValue(Crippled, now as float)
	endif
	if (fresh > 0)
		akTarget.PlaceAtMe(Blast)
		Log(fresh + " limb(s) newly crippled (limbs " + known + " -> " + now + "): burst")
	else
		Log("no new crippled limb (limbs " + known + " -> " + now + ")")
	endif
EndEvent

; testing traces for the debug recorder (debug/build_recorder.py); release builds strip them with their calls
Function Log(string asText) DebugOnly
	Debug.TraceUser("CLM", GetBaseObject() + " on " + GetTargetActor() + ": " + asText)
EndFunction
