#!/usr/bin/python

import argparse
import configparser
import getopt
import os
import sys
import platform
import time
import math
import random

from modules import configuration, sequencer_link
from modules.rendering import appWindow
from modules.configuration import bcolors, pieceLogger

import subprocess
from subprocess import check_output
from multiprocessing import Process, Queue

"""
This file runs as a daemon to mange the sequence of players
Mange is right
I can barely remember how this works

basically it starts a new player and kills off the previous one over and over again to
avoid a memory leak by having one player re-load new configs that I had the last time
not elegant but way more maintainable  ;)

"""


def timeChecker(sequenceConfig, config):
    sequenceConfig.currentTime = time.time()

    # uncomment to debug
    # pieceLogger(
    #     f"** sequence-player.py checking the time ... {str(round(sequenceConfig.currentTime - sequenceConfig.startTime))} / {str(sequenceConfig.currentPieceDuration)}"
    #     + ""
    #     + bcolors.ENDC
    # )

    # Key-controlled sequences only auto-launch the first piece; after that,
    # pieces change only when a player sends a key (see _handle_player_message)
    if sequenceConfig.partOfKeyControlledConfig and sequenceConfig.playCount > 0:
        return

    if sequenceConfig.currentTime - sequenceConfig.startTime > sequenceConfig.currentPieceDuration:
        work = _select_next_piece(sequenceConfig)
        _launch_next_player(sequenceConfig, work)
        _kill_old_players(sequenceConfig)


def _handle_player_message(sequenceConfig, message):
    """A player called back. Currently: "key:<n>" -> play workList[n-1] from the manifest."""
    pieceLogger(f"Sequencer received from player: {message}", 6, True)

    if not message.startswith("key:"):
        return

    try:
        index = int(message.split(":", 1)[1]) - 1
    except ValueError:
        return

    if not 0 <= index < len(sequenceConfig.workList):
        pieceLogger(f"Sequencer: no workList entry for {message}", 1)
        return

    work = sequenceConfig.workList[index]
    pieceLogger(f"Sequencer: key-selected piece {index}: {work}", 6, True)

    # restart the clock with this piece's own min/max duration, and (in-order mode)
    # carry on the sequence from here
    sequenceConfig.startTime = time.time()
    sequenceConfig.currentPieceDuration = round(random.uniform(work[1], work[2]))
    sequenceConfig.playOrder = index
    _launch_next_player(sequenceConfig, work)
    _kill_old_players(sequenceConfig)

    # remember this piece so it plays first the next time the sequencer starts
    _write_play_first(sequenceConfig, sequenceConfig.workListManifest[index])


def _write_play_first(sequenceConfig, pieceName):
    # write to a temp file then swap it in, so a power cut mid-write can't leave
    # a truncated/empty playfirst file behind
    tmpFile = f"{sequenceConfig.playFirstFile}.tmp"
    try:
        with open(tmpFile, "w") as _file:
            _file.write(pieceName)
            _file.flush()
            os.fsync(_file.fileno())
        os.replace(tmpFile, sequenceConfig.playFirstFile)
        pieceLogger(f"Sequencer: saved play-first piece {pieceName}", 6, False)
    except Exception as e:
        pieceLogger(f"Sequencer: could not write {sequenceConfig.playFirstFile}: {e}", 1)


def _select_next_piece(sequenceConfig):
    sequenceConfig.startTime = time.time()

    firstPiece = getattr(sequenceConfig, "firstPieceToPlay", None)
    if firstPiece is not None:
        # honour the startup choice (e.g. from seq--playfirst.cfg) once
        sequenceConfig.firstPieceToPlay = None
        sequenceConfig.playOrder = firstPiece
        pieceToPlay = firstPiece
    elif sequenceConfig.playInOrder:
        sequenceConfig.playOrder = (sequenceConfig.playOrder + 1) % len(sequenceConfig.workList)
        pieceToPlay = sequenceConfig.playOrder
    else:
        pieceToPlay = random.randrange(len(sequenceConfig.workList))

    work = sequenceConfig.workList[pieceToPlay]
    pieceLogger(f"Piece Playing is: {pieceToPlay} {work}", 6, True)

    sequenceConfig.currentPieceDuration = round(random.uniform(work[1], work[2]))
    return work


def _launch_next_player(sequenceConfig, work):
    scriptsPath = f"{os.path.dirname(__file__)}/"
    commandString = f"{scriptsPath}player.py"

    cmd = ["python3", commandString, "-cfg", f"{work[0]}"]
    if work[3]:
        cmd += ["-brightnessOverride", f"{work[3]}"]
    if sequenceConfig.partOfKeyControlledConfig:
        cmd += ["-partOfKeyControlledConfig", "True"]
        if sequenceConfig.controlPort:
            # lets the player call back to us (see modules/sequencer_link.py)
            cmd += ["-sequencerPort", str(sequenceConfig.controlPort)]

    pieceLogger("Sequencer is calling : " + " ".join(cmd[1:]), 6, True)
    subprocess.Popen(cmd)
    sequenceConfig.playCount += 1


def _kill_old_players(sequenceConfig):
    time.sleep(3)

    try:
        listOfProcs = check_output("ps -ef | pgrep -f -a player", stdin=None, stderr=None, shell=True, universal_newlines=True).split("\n")
        pieceLogger("Sequencer is killing off old window(s)", 6, True)
        pieceLogger(f"count play : {sequenceConfig.playCount}", 6, False)
        pieceLogger(f"Running player instances are : {len(str(sequenceConfig.currentPID))}", 6, False)
        pieceLogger(listOfProcs, 6, False)
        listToCheck = listOfProcs[:-2]
        pieceLogger(listToCheck, 6, False)

        if len(listToCheck) == 2:
            # just kill the first in the list (i.e. the oldest player running)
            # but this does not cover if there are more than two running ....
            subprocess.run([f"kill {listToCheck[0]}"], shell=True, check=True)
        elif len(listToCheck) > 2:
            try:
                for p in listToCheck[:-1]:
                    if str(sequenceConfig.currentPID) not in p:
                        len(str(sequenceConfig.currentPID))
                        pieceLogger(f"{str(sequenceConfig.currentPID)} : Should be killing {p}", 6, False)
                        len(str(sequenceConfig.currentPID))
                        subprocess.run([f"kill {p}"], shell=True, check=True)
            except Exception as e:
                pieceLogger(e, 1)
    except Exception as e:
        pieceLogger(e,1)

    pieceLogger("", 6, True)

        # end try


def loadWorkConfig(work, sequenceConfig):

    workconfig = configparser.ConfigParser()
    # config = configuration.Config()
    config = configuration.ArtWorkConfig("SEQUENCER PLAYER")
    config.startTime = time.time()
    config.currentTime = time.time()
    config.reloadConfig = False
    config.doingReload = False
    config.checkForConfigChanges = False
    config.brightnessOverride = work[3]
    config.partOfKeyControlledConfig = sequenceConfig.partOfKeyControlledConfig

    config.renderImageFull = sequenceConfig.renderImageFull
    config.isRunning = True
    # This is so the Player does not create a window
    config.standAlone = False
    config.callBack = lambda: timeChecker(sequenceConfig, config)

    config.MID = ""
    config.path = sequenceConfig.path
    config.startingUp = True

    argument = f"{config.path}/configs/{work[0]}"

    pieceLogger(f"Sequencer: first work cfg {work[0]}", 6, True)
    pieceLogger(f"Sequencer: loading {argument}", 6, False)

    workconfig.read(argument)
    config.fileName = argument
    sequenceConfig.currentPID = os.getpid()

    pieceLogger(f"Sequence Player PID is: {sequenceConfig.currentPID}",6, False)

    callBack(sequenceConfig, config)


def callBack(sequenceConfig, config):
    while True:
        if sequenceConfig.controlSocket is not None:
            # blocks for up to 1s, but wakes immediately if a player calls back
            message = sequencer_link.receive(sequenceConfig.controlSocket)
            if message:
                _handle_player_message(sequenceConfig, message)
        else:
            time.sleep(1)
        timeChecker(sequenceConfig, config)


def loadConfigFile():
    parser = argparse.ArgumentParser(description="Process")
    parser.add_argument("-mname", type=str, default="local", help="machine name (optional)")
    parser.add_argument("-path", type=str, default="./", help="directory (optional)")
    parser.add_argument(
        "-cfg",
        type=str,
        required=False,
        help="Config File - just need sub-folder and name - e.g. p4-6x5/repeater.cfg",
    )
    parser.add_argument(
        "-brightnessOverride",
        type=int,
        help="brightness param to override the config value (optional)",
    )

    pieceLogger(parser.parse_args())
    return parser.parse_args()


def loadSequenceFile():
    # pieceLogger(f"************************************************")
    global sequenceConfig
    args = loadConfigFile()

    if args.cfg != None:

        workconfig = configparser.ConfigParser()

        pieceLogger(f"Inital Sequencer Arguments: {args}", 6, False)

        # sequenceConfig = configuration.Config()
        sequenceConfig = configuration.ArtWorkConfig("SEQUENCER")
        sequenceConfig.startTime = time.time()
        sequenceConfig.currentTime = time.time()
        sequenceConfig.MID = args.mname
        sequenceConfig.path = args.path

        pieceLogger(f"script: sys.argv[0] is {repr(sys.argv[0])}", 6, False)
        pieceLogger(f"script: __file__ is {repr(__file__)}", 6, False)
        pieceLogger(f"script: cwd is {repr(os.getcwd())}", 6, False)
        pieceLogger(f"config: path  is {repr(args.path)}", 6, False)

        # Automating the config path a bit better
        # assumes that if no -path is specified, it defaults to ./ so
        # just to be sure get the abs path
        if sequenceConfig.path == "./":
            sequenceConfig.path = __file__.replace("sequencer.v2.py", "") + "/"

        argument = f"{sequenceConfig.path}configs/{args.cfg}"

        pieceLogger(f"-cfg sequencer argument: {argument}", 6, False)
        workconfig.read(argument)

        sequenceConfig.fileName = argument
        sequenceConfig.fileNameRaw = args.cfg

        sequenceConfig.playInOrder = workconfig.getboolean("displayconfig", "playInOrder")
        # _select_next_piece advances before picking, so start at -1 to open on the first entry
        sequenceConfig.playOrder = -1


        # CHECK IF A PLAYFIRST FILE EXISTS...
        playFirstPiece = ""
        playFirstPath = argument[0:argument.rfind("/")+1]
        playFirstFile = f"{playFirstPath}seq--playfirst.cfg"
        sequenceConfig.playFirstFile = playFirstFile
        if os.path.isfile(playFirstFile) :
            pieceLogger(playFirstPath)
            with open(playFirstFile, "r+") as _file:
                listOfLines = [line for line in _file]
            playFirstPiece = listOfLines[0].strip() if listOfLines else ""


        sequenceConfig.workListManifest = list(workconfig.get("displayconfig", "workList").split(","))
        sequenceConfig.currentPieceDuration = 1
        sequenceConfig.playCount = 0

        sequenceConfig.workList = []

        sequenceConfig.controlSocket = None
        sequenceConfig.controlPort = None
        sequenceConfig.partOfKeyControlledConfig = workconfig.getboolean("displayconfig", "partOfKeyControlledConfig", fallback=False)
        if sequenceConfig.partOfKeyControlledConfig:
            try:
                # number keys 1..9 in a player select workList entries (see _handle_player_message)
                sequenceConfig.controlSocket, sequenceConfig.controlPort = sequencer_link.open_listener()
                pieceLogger(f"Sequencer listening for players on port {sequenceConfig.controlPort}", 6, True)
            except Exception as e:
                pieceLogger(e, 1)
                sequenceConfig.partOfKeyControlledConfig = False

        for w in sequenceConfig.workListManifest:
            work = workconfig.get(w, "work")
            minDuration = float(workconfig.get(w, "minDuration"))
            maxDuration = float(workconfig.get(w, "maxDuration"))
            try:
                brightnessOverride = float(workconfig.get(w, "brightnessOverride"))
            except Exception as e:
                pieceLogger(f" ==> brightnessOverride not defined {e} ", 1)
                brightnessOverride = None

            sequenceConfig.workList.append([work, minDuration, maxDuration, brightnessOverride, sequenceConfig.partOfKeyControlledConfig])

        pieceLogger("WorkList:", 6, True)
        pieceLogger(sequenceConfig.workList, 6, False)

        sequenceConfig.mainAppWindow = appWindow.AppWindow(sequenceConfig)
        sequenceConfig.mainAppWindow.setUp()
        sequenceConfig.mainAppWindow.createMainCanvas()

        if sequenceConfig.playInOrder :
            pieceToPlay = 0
        else :
            pieceToPlay = round(random.SystemRandom().uniform(0, len(sequenceConfig.workList) - 1))

        if playFirstPiece in sequenceConfig.workListManifest :
            pieceToPlay = sequenceConfig.workListManifest.index(playFirstPiece)
        elif playFirstPiece != "" :
            pieceLogger(f"playfirst piece '{playFirstPiece}' not in workList - ignoring", 1)

        # the first player is actually launched by timeChecker -> _select_next_piece
        sequenceConfig.firstPieceToPlay = pieceToPlay

        pieceLogger(pieceToPlay,6, True)
        pieceLogger(sequenceConfig.workList[pieceToPlay],6, False)
        loadWorkConfig(sequenceConfig.workList[pieceToPlay], sequenceConfig)




def main():
    # global config, threads

    loadSequenceFile()

    """
    # Threading now handled by renderer - e.g. see modules/render.py
    thrd = threading.Thread(target=configure)
    threads.append(thrd)
    thrd.start()
    """


# Kick off .......
if __name__ == "__main__":
    main()
