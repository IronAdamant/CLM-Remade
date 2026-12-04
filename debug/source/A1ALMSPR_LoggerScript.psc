Scriptname A1ALMSPR_LoggerScript extends Quest
{CLM sprint test (debug/build_sprint_test.py, testing only, never shipped). Measures how fast the player really moves
and writes one line per stretch of walking/running or sprinting to Logs/Script/User/CLM_Sprint.0.log: how long,
average and top speed (game units per second, from the player's position), SpeedMult, power armour.
Vanilla speeds for comparison: walk about 90-110, run about 300-375, sprint 500.}

ActorValue Property SpeedMult Auto Const Mandatory
float Property SprintMult = 1.0 Auto Const
{The sprint multiplier this test plugin was built with, for the log}
float Property Interval = 0.25 Auto Const

string Property LogName = "CLM_Sprint" AutoReadOnly

bool started
float lastX
float lastY
float lastT
int moving          ; 0 standing, 1 walking or running, 2 sprinting
float startT
float sum
float top
int samples

Event OnInit()
	; a start-game-enabled quest runs OnInit twice: start once
	If started
		Return
	EndIf
	started = True
	Begin("sprint test started")
EndEvent

Event Actor.OnPlayerLoadGame(Actor akSender)
	Begin("game loaded")
EndEvent

Function Begin(string asWhy)
	Debug.OpenUserLog(LogName)  ; user logs close when the game quits; reopening an open one is harmless
	Actor player = Game.GetPlayer()
	RegisterForRemoteEvent(player, "OnPlayerLoadGame")
	Log(asWhy + ": player sprint speed x" + SprintMult + " (vanilla sprint 500, so now " + (500.0 * SprintMult) as int + \
		"). SpeedMult " + player.GetValue(SpeedMult) as int + ". Vanilla: walk ~90-110, run ~300-375.")
	moving = 0
	lastT = 0.0
	StartTimer(Interval)
EndFunction

Event OnTimer(int aiTimerID)
	Actor player = Game.GetPlayer()
	float t = Utility.GetCurrentRealTime()
	float x = player.GetPositionX()
	float y = player.GetPositionY()
	float dt = t - lastT
	If lastT > 0.0 && dt > 0.05 && dt < 2.0     ; a longer gap: a menu, loading screen or the game paused
		float dx = x - lastX
		float dy = y - lastY
		float speed = Math.Sqrt(dx * dx + dy * dy) / dt
		If speed < 5000.0                         ; not a teleport or fast travel
			int now = 0
			If player.IsSprinting()
				now = 2
			ElseIf speed > 20.0
				now = 1
			EndIf
			If now != moving
				Finish(player, t)
				moving = now
				startT = t
				sum = 0.0
				top = 0.0
				samples = 0
			EndIf
			If now != 0
				sum += speed
				samples += 1
				If speed > top
					top = speed
				EndIf
			EndIf
		EndIf
	EndIf
	lastX = x
	lastY = y
	lastT = t
	StartTimer(Interval)
EndEvent

Function Finish(Actor akPlayer, float afNow)
	If moving == 0 || samples < 3
		Return
	EndIf
	string what = "walk/run"
	If moving == 2
		what = "SPRINT  "
	EndIf
	string pa = ""
	If akPlayer.IsInPowerArmor()
		pa = ", in power armour"
	EndIf
	Log(what + " " + ((afNow - startT) * 10.0) as int / 10.0 + "s: average " + (sum / samples) as int + ", top " + \
		top as int + " units/s. SpeedMult " + akPlayer.GetValue(SpeedMult) as int + pa)
EndFunction

Function Log(string asText)
	Debug.TraceUser(LogName, asText)
EndFunction
