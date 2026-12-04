Scriptname A1ALMMGEF_DelayedStrikeEffect extends ActiveMagicEffect
{CLM 2.2 Doom-Bringin' and Archimedes Callin': on a target that was hit. Delay seconds later it takes Damage and
Blast (optional) goes off where it stands. A hit that kills (the target is dead or at 0 health when the effect
starts) arms nothing and uses no cooldown. If the effect ends before Delay for any reason (the target died, the
effect was removed), the strike still waits for the rest of Delay and then lands where the target is.
With CooldownEffect / CooldownSpell the wielder can only start one strike per cooldown: the spell puts the
(do-nothing) effect on them for that long. With BusyFlag (an actor value of CLM's own, 0 by default) a target that
is waiting for a strike cannot be given another: the value is 1 on it until the strike lands. The enchantment
itself has no conditions, so every hit starts a new instance and this script decides.
Round 2 (2026-12-04): a killing shot used to arm a strike that landed at once on the body, which looked like a
second explosion after the kill and a timer that did not wait.}

ActorValue  Property Health                 const auto mandatory
float       Property Delay          = 1.5   const auto
float       Property Damage         = 0.0   const auto
Explosion   Property Blast                  const auto
MagicEffect Property CooldownEffect         const auto
Spell       Property CooldownSpell          const auto
ActorValue  Property BusyFlag               const auto
int                  TimerID        = 1     const
Actor Victim
bool  Armed = false
float StartedAt = 0.0

Event OnEffectStart(Actor akTarget, Actor akCaster)
	if (!akTarget)
		return
	endif
	StartedAt = Utility.GetCurrentRealTime()
	if (akTarget.IsDead() || akTarget.GetValue(Health) <= 0.0)
		Log("the hit killed the target: not armed, no cooldown")
		return
	endif
	if (CooldownEffect && akCaster)
		if (akCaster.HasMagicEffect(CooldownEffect))
			Log("on cooldown")
			return
		endif
		if (CooldownSpell)
			CooldownSpell.Cast(akCaster, akCaster)
		endif
	endif
	if (BusyFlag)
		if (akTarget.GetValue(BusyFlag) > 0.0)
			Log("already doomed (" + BusyFlag + " is " + akTarget.GetValue(BusyFlag) + "): not armed")
			return
		endif
		akTarget.SetValue(BusyFlag, 1.0)
	endif
	Victim = akTarget
	Armed = true
	StartTimer(Delay, TimerID)
	Log("armed by " + akCaster + ": " + Damage + " damage and " + Blast + " in " + Delay + " s")
EndEvent

Event OnTimer(int aiTimerID)
	if (aiTimerID == TimerID)
		Log("timer fired after " + Elapsed() + " s, armed " + Armed)
		Strike()
	endif
EndEvent

Event OnEffectFinish(Actor akTarget, Actor akCaster)
	if (Armed)                     ; ended before the timer (the target died, or the effect was removed)
		CancelTimer(TimerID)
		float left = Delay - Elapsed()
		Log("effect finished after " + Elapsed() + " s while still armed: striking in " + left + " s")
		if (left > 0.0)
			Utility.Wait(left)
		endif
		Strike()
	else
		Log("effect finished after " + Elapsed() + " s")
	endif
EndEvent

Function Strike()
	if (!Armed || !Victim)
		return
	endif
	Armed = false
	CancelTimer(TimerID)
	if (BusyFlag)
		Victim.SetValue(BusyFlag, 0.0)
	endif
	if (Blast)
		Victim.PlaceAtMe(Blast)
	endif
	bool dead = Victim.IsDead()
	if (Damage > 0.0 && !dead)
		Victim.DamageValue(Health, Damage)
	endif
	Log("struck " + Victim + " after " + Elapsed() + " s: damage " + Damage + ", blast " + Blast + ", was dead " + dead)
EndFunction

float Function Elapsed()
	return Utility.GetCurrentRealTime() - StartedAt
EndFunction

; testing traces for the debug recorder (debug/build_recorder.py); release builds strip them with their calls
Function Log(string asText) DebugOnly
	Debug.TraceUser("CLM", GetBaseObject() + " on " + GetTargetActor() + ": " + asText)
EndFunction
