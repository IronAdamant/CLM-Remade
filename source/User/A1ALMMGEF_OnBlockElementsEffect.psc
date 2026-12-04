Scriptname A1ALMMGEF_OnBlockElementsEffect extends ActiveMagicEffect
{CLM 2.2 Parryin' (Elements): a cut-down copy of A1ALMMGEF_OnBlockEffect. On a melee or unarmed hit the wearer
BLOCKED, each of Spells has its own ChanceEach roll and the winners are cast on the attacker. One blocked hit can
raise several hit events, so after a parry further hits are ignored for Lockout seconds: one roll per spell per block.}

Keyword Property WeaponTypeHandtoHand         const auto mandatory
Keyword Property WeaponTypeUnarmed            const auto mandatory
Keyword Property WeaponTypeMelee1H            const auto mandatory
Keyword Property WeaponTypeMelee2H            const auto mandatory
Spell[] Property Spells                       const auto mandatory
float   Property ChanceEach           = 0.5   const auto
float   Property Lockout              = 0.5   const auto
int              TimerID              = 1     const
bool             Locked               = false
int              Ignored              = 0

Event OnEffectStart(Actor akTarget, Actor akCaster)
	RegisterForHitEvent(akTarget)
	Log("started")
EndEvent

Event OnHit(ObjectReference akTarget, ObjectReference akAggressor, Form akSource, Projectile akProjectile, bool abPowerAttack, bool abSneakAttack, bool abBashAttack, bool abHitBlocked, string apMaterial)
	bool melee = akSource && (akSource.HasKeyword(WeaponTypeHandtoHand) || akSource.HasKeyword(WeaponTypeUnarmed) || akSource.HasKeyword(WeaponTypeMelee1H) || akSource.HasKeyword(WeaponTypeMelee2H))
	if (melee && abHitBlocked && Locked)
		Ignored += 1
		Log("blocked hit by " + akAggressor + " ignored: hit event " + (Ignored + 1) + " within " + Lockout + " s of a parry")
	elseif (melee && abHitBlocked)
		Locked = true
		Ignored = 0
		StartTimer(Lockout, TimerID)
		Actor wearer = akTarget as Actor
		Actor attacker = akAggressor as Actor
		int cast = 0
		int i = 0
		while (i < Spells.Length)
			bool won = ChanceEach >= Utility.RandomFloat(0.0, 1.0)
			if (won && Spells[i] && wearer && attacker && !attacker.IsDead())
				Spells[i].Cast(wearer, attacker)
				cast += 1
			endif
			Log("parried " + akAggressor + ": roll for " + Spells[i] + " " + won)
			i += 1
		endwhile
		Log("parried " + akAggressor + " with " + akSource + ": " + cast + " of " + Spells.Length + " cast")
	else
		Log("hit by " + akAggressor + " with " + akSource + ": melee " + melee + ", blocked " + abHitBlocked)
	endif
	RegisterForHitEvent(akTarget)
EndEvent

Event OnTimer(int aiTimerID)
	if (aiTimerID == TimerID)
		Log("lockout over: " + (Ignored + 1) + " hit events for that block")
		Locked = false
	endif
EndEvent

; testing traces for the debug recorder (debug/build_recorder.py); release builds strip them with their calls
Function Log(string asText) DebugOnly
	Debug.TraceUser("CLM", GetBaseObject() + " on " + GetTargetActor() + ": " + asText)
EndFunction
