# GIT - How to sync this fork with Silvan's origin

 git remote -v (just to show that this fork is "upstream")

 git fetch upstream 

 git merge upstream/main

 git push origin main

# DLL Rebuild(after pull/sync)

 Open "PowerShell" as admin

 Run - & "C:\Program Files\Epic Games\UE_5.8\Engine\Build\BatchFiles\Build.bat" AlliesEditor Win64 Development "-Project=c:\Users\Orel Natan\Documents\Unreal Projects\Allies\Allies.uproject" -WaitMutex

 # To view shapes on runtime:

 rts.hover.debugdraw 1

# To view Navmesh on runtime:

 show Navigation
 nav.DrawDistance 100000

# See play on slow motion

 slomo 0.1 - (runs at 1/10 speed)
 slomo 1 - (back to normal) 