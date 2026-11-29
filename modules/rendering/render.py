import datetime
import os
import sys
import random
import time
import tkinter as tk
import gc
import PIL
import PIL.Image
import PIL.ImageTk
import numpy

from PIL import (
    Image,
    ImageDraw,
    ImageEnhance,
    ImageFilter,
    ImageTk,
    ImageChops,
)

from modules.configuration import ArtWorkConfig, pieceLogger
from modules import sequencer_link
from modules.filters import ditherFilter
from modules.filters import pixelSort
from modules.filters import colorSeparator

# from tkVideoPlayer import TkinterVideo
# from Tkinter import *
# import tkMessageBox

# ----------------------------------------- #

global root
global work, config
memoryUsage = 0
debug = False
counter = 0

canvasOffsetX = 4
canvasOffsetY = 7
buff = 8


# ----------------------------------------- #


def update_duration():
    """updates the duration after finding the duration"""
    # duration = config.videoplayer.video_info()["duration"]
    loc = config.videoplayer.current_duration()
    if loc > 40:
        config.videoplayer.seek(0)


def key_handler(event):
    global config
    # pieceLogger(event.char, event.keysym, event.keycode)
    if event.keycode == 822083616:
        config.spaceBarAction()
        saveImageToFile()


def setUp(config):
    # global root, canvasOffsetX, canvasOffsetY, buff, config
    pieceLogger(" >> ** Setting up the window and rendering", 3, True)
    gc.enable()

    config.imageArrayForSaving = []
    config.frameCount = 0
    config.frameCountLimit = 2

    if config.MID == "studio-mac":
        config.path = "./"
        windowOffset = [1900, 20]
        windowOffset = [2560, 24]
        # windowOffset = [4,45]
    else:
        windowOffset = [-1, 13]
    windowOffset = [config.windowXOffset, config.windowYOffset]
    # -----> this is somewhat arbitrary - just to get the things aligned
    # after rotation
    # if(config.rotation == 90) : canvasOffsetY = -25

    # pieceLogger(buff)
    root = tk.Tk()
    w = config.windowWidth + buff
    h = config.windowHeight + buff
    x = windowOffset[0]
    y = windowOffset[1]

    config.screenPositionX = x
    config.screenPositionY = y

    root.overrideredirect(config.noWindowChrome)
    # for less chrome, no titlebar etc
    # root.overrideredirect(True)

    path = os.path.join(os.path.dirname(sys.modules[__name__].__file__), '../../cntrlscripts/leddeliico/ledeli.png')
    ico = Image.open(path)
    photo = ImageTk.PhotoImage(ico)
    root.wm_iconphoto(False, photo)
    _config : ArtWorkConfig = config
    root.title(f"{_config.work}: {_config.fileNameRaw}")
    

    try:
        # screen_width = root.winfo_screenwidth()
        # screen_height = root.winfo_screenheight()
        # root.geometry("%dx%d+%d+%d" % (600, round(.9*screen_height), round(3*screen_width/4), round(0*screen_height/3)))
        root.geometry("%dx%d+%d+%d" % (w, h, x, y))
    except Exception as e:
        root.geometry("%dx%d+%d+%d" % (w, h, x, y))
        pieceLogger(e, 1)

    # root.protocol("WM_DELETE_WINDOW", on_closing)

    # Button(root, text="Quit", command=root.quit).pack(side="bottom")
    root.lift()

    config.root = root

    cnvs = tk.Canvas(
        root,
        width=config.screenWidth + buff,
        height=config.screenHeight + buff,
        border=0,
        cursor="none",
    )
    config.cnvs = cnvs
    config.cnvs.create_rectangle(0, 0, config.screenWidth + buff, config.screenHeight + buff, fill="black")
    # config.cnvs.pack()
    config.cnvs.place(
        bordermode="outside",
        width=config.screenWidth + buff,
        height=config.screenHeight + buff,
    )

    # if config.saveToFile:
    #     root.bind("<Key>", key_handler, config)

    def set_animation(event):
        # Number keys 1..9 ask the sequencer to switch to that entry in the
        # manifest workList. The sequencer owns the list; we just send the key.
        pieceLogger(f" >> key event: keysym={event.keysym!r} char={event.char!r}", 6)
        # keysym catches numpad digits too ("KP_1"), which on Linux can arrive
        # with an empty char depending on NumLock
        digit = event.keysym[-1] if event.keysym and event.keysym[-1].isdigit() else ""
        if digit:
            sent = sequencer_link.notify_sequencer(config, f"key:{digit}")
            pieceLogger(f" >> key {digit} -> sequencer port {getattr(config, 'sequencerPort', None)} sent={sent}", 6)

    def grab_focus():
        # On Linux window managers focus_force() is ignored until the window is
        # actually mapped, so (re)request it once it is on screen
        root.lift()
        root.focus_force()
        config.cnvs.focus_set()

    try:
        pieceLogger(
            f" >> key control: partOfKeyControlledConfig={getattr(config, 'partOfKeyControlledConfig', None)} "
            f"sequencerPort={getattr(config, 'sequencerPort', None)}",
            6,
        )
        if getattr(config, "partOfKeyControlledConfig", False):
            # bind_all so keys reach us whichever widget inside the window has focus
            root.bind_all("<KeyRelease>", set_animation)
            root.bind("<Map>", lambda e: root.after(200, grab_focus))
            root.after(500, grab_focus)
    except Exception as e :
        pieceLogger(e)
        config.partOfKeyControlledConfig =  False
    # cnvs2 = tk.Canvas(root, width=config.screenWidth + buff, height=config.screenHeight + buff, border=-4)
    # config.cnvs2 = cnvs2
    # config.cnvs2.create_rectangle(0, 0, config.screenWidth + buff, config.screenHeight + buff, fill="black")
    # config.cnvs2.pack()
    # config.cnvs2.place(bordermode='outside', width=config.screenWidth + buff, height=config.screenHeight + buff, x=config.screenWidth + 2)

    # tempImage = PIL.ImageTk.PhotoImage(config.renderImageFull)
    tempImage = ImageTk.PhotoImage(config.renderImageFull)
    config.cnvs._image_id = config.cnvs.create_image(canvasOffsetX, canvasOffsetY, image=tempImage, anchor="nw", tag="mainer")

    # config.cnvs.update()
    # config.cnvs.update_idletasks()

    config.torqueAngle = 0

    # videoplayer = TkinterVideo(master=root, scaled=True)
    # videoplayer.load("/Users/lamshell/Desktop/Untitled.mov")
    # videoplayer.place(bordermode="ignore", width=360, height=160,x=10,y=10)
    # videoplayer.play()  # play the video
    # config.videoplayer = videoplayer

    root.after(100, startWork)
    root.call("wm", "attributes", ".", "-topmost", "1")
    # added for key-event captures
    root.focus_force()
    root.mainloop()


# ----------------------------------------- #


def on_closing():
    global root
    return True


# ----------------------------------------- #


def writeImage(baseName, renderImage):
    # baseName = "outputquad3/comp2_"
    fn = f"{baseName}.png"
    renderImage.save(fn)


def startWork(*args):
    # global config, work, root, counter
    global counter

    # NOTE: runWork()'s loop calls directly into Tkinter (config.cnvs,
    # PIL.ImageTk) on every iteration via config.render/updateCanvas, so this
    # must stay on the main thread. root.after(100, startWork) already gives
    # Tk one event-loop tick before this synchronous loop takes over; it
    # self-pumps the event queue via config.cnvs.update() inside
    # updateCanvas(). See modules/rendering/multiplayer.py for the (much
    # larger) refactor needed to safely run this on a background thread.
    try:
        work.runWork()
    except tk.TclError as details:
        pieceLogger(details)
        exit()


# ----------------------------------------- #


def updateCanvas():
    # global canvasOffsetX, canvasOffsetY, root, counter, buff
    global counter
    # For testing ...
    # draw1  = ImageDraw.Draw(config.renderImageFull)
    # draw1.rectangle((xOffset+32,yOffset,xOffset + 32 + 32, yOffset +32), fill=(255,100,0))
    counter += 1
    if counter > 1000:
        # pieceLogger(gc.get_count())
        # I don't know if this really really helps
        gc.collect()
        counter = 0

    # This significantly helped performance !!
    config.cnvs.delete("main")
    if config.doRotationLast :
        _temp = config.renderImageFull
        _temp = _temp.rotate(config.rotation)
        config.cnvs._image_tk = PIL.ImageTk.PhotoImage(_temp)
    else :
        config.cnvs._image_tk = PIL.ImageTk.PhotoImage(config.renderImageFull)
    config.cnvs._image_id = config.cnvs.create_image(
        canvasOffsetX,
        canvasOffsetY,
        image=config.cnvs._image_tk,
        anchor="nw",
        tag="main",
    )
    config.cnvs.update()

    # update_duration()

    # config.cnvs2.delete("main")
    # config.cnvs2._image_tk = PIL.ImageTk.PhotoImage(config.renderImageFull)
    # config.cnvs2._image_id = config.cnvs2.create_image(canvasOffsetX -4, canvasOffsetY, image=config.cnvs2._image_tk, anchor='nw', tag="main")
    # config.cnvs2.update()

    # This *should* be more efficient
    # config.cnvs.update_idletasks()
    # root.update()

    ############################################################
    ######  Check if config file has changed and reload    #####
    ############################################################

    if config.checkForConfigChanges:
        relaunchOnChange(config)


# TODO Rename this here and in `updateCanvas`
def relaunchOnChange(config):
    currentTime = time.time()
    configurationDirectory = os.path.dirname(config.fileName)

    files = [f for f in os.listdir(f"{configurationDirectory}") 
             if os.path.isfile(os.path.join(f"{configurationDirectory}", f))
             ]

    # f = os.path.getmtime(config.fileName)
    f2 = os.path.getmtime(f"{config.path}pieces/{config.work}.py")

    fileHasChanged  = False
    for f in files :
        fModTime = os.path.getmtime(f"{configurationDirectory}/{f}")
        _delta = currentTime - fModTime
        if _delta <=1 : fileHasChanged = True

    config.delta = currentTime - f2
    # config.delta2 = currentTime - f2

    # if config.delta <= 1 or config.delta2 <= 1:
    if config.delta <= 1 or fileHasChanged:
        if not config.reloadConfig:
            pieceLogger(f" >> ** LAST MODIFIED DELTA: {str(config.delta)} **", 3)
            pieceLogger(f" >> ** LAST MODIFIED DELTA: {str(config.initialArgs)} **", 3)
            # commadStringPyth = "python3 /Users/lamshell/Documents/Dev/RPI/player.py -path /Users/lamshell/Documents/Dev/RPI/ -mname studio -cfg "

            if config.doFullReloadOnChange:
                os.system(config.path + "/cntrlscripts/restart_player_dev.sh" + " " + config.initialArgs + "&")
            # commadStringPyth = ""
            # os.system(commadStringPyth + config.initialArgs + "&")
            else:
                config.doingReload = True
                # NEED TO PASS BACK THIS CONFIG TO THE RELOAD ... otherwise loses reference
                config.loadFromArguments(True, config)
        config.reloadConfig = True
    else:
        config.reloadConfig = False

        # if config.delta2 <= 1:
        #     commadStringPyth = "python3 /Users/lamshell/Documents/Dev/LEDELI/RPI/player.py -mname studio -cfg "
        # os.system("ps -ef | pgrep -f player | xargs sudo kill -9;")
        # os.system(commadStringPyth + config.fileNameRaw + "&")


# ----------------------------------------- #


def _applyColorSep(xOffset=0, yOffset=0):
    _colorSep(xOffset, yOffset)


def _colorSep(xOffset=0, yOffset=0):
    _tempImage = config.renderImageFull.copy()
    _tempImage = colorSeparator(_tempImage, xOffset, yOffset, config)
    _remapImageBlockSection = (100, 50, 300, 200)
    _remapImageBlockDestination = (100, 50)
    crop = _tempImage.crop(_remapImageBlockSection)
    crop = crop.convert("RGBA")
    _f = crop.filter(ImageFilter.DETAIL)
    # _f = crop.filter(ImageFilter.SMOOTH)
    # _f = crop.filter(ImageFilter.SMOOTH_MORE)
    # _f = crop.filter(ImageFilter.EMBOSS)
    # _f = crop.filter(ImageFilter.EDGE_ENHANCE)

    # _f = crop.filter(ImageFilter.CONTOUR)

    # _f = ImageChops.add(crop,_f,2.5,0)
    # _f = ImageChops.add(crop,_f,2.95,0)

    config.renderImageFull.paste(_f, _remapImageBlockDestination, _f)


# ----------------------------------------- #


def _applyDitherFilter(xOffset, yOffset):
    if not config.useFilters:
        return
    if config.filterRemap:
        _ditherReMapPrep(xOffset, yOffset)
    else:
        config.renderImageFull = ditherFilter(config.renderImageFull, xOffset, yOffset, config)


def _ditherReMapPrep(xOffset, yOffset):
    config.tempImage = config.renderImageFull.copy()
    config.tempImage = ditherFilter(config.tempImage, xOffset, yOffset, config)
    crop = config.tempImage.crop(config.remapImageBlockSection)
    crop = crop.convert("RGBA")
    if config.ditherFilterBrightness != 1.0:
        crop = ImageEnhance.Brightness(crop).enhance(config.ditherFilterBrightness)
    config.renderImageFull.paste(crop, config.remapImageBlockDestination, crop)


def _reMapBlock(sectionName):
    _name = "remapImageBlock"
    _num = sectionName.split(_name)[1]
    _section = config.__getattribute__(f"{_name}Section{_num}")
    _sectionDestination = config.__getattribute__(f"{_name}Destination{_num}")
    _sectionRotation = config.__getattribute__(f"{_name}Section{_num}Rotation")

    crop = config.renderImageFull.crop(_section)
    if _sectionRotation != 0:
        crop = crop.convert("RGBA")
        crop = crop.rotate(_sectionRotation, resample=Image.NEAREST, expand=1)
    crop = crop.convert("RGBA")
    config.renderImageFull.paste(crop, _sectionDestination, crop)


def _reMapBlockShift(sectionName):
    _name = sectionName
    _section = config.__getattribute__(f"{_name}Section")
    _nonsection = config.__getattribute__(f"{_name}StableSection")
    _sectionDestination = config.__getattribute__(f"{_name}Destination")

    crop = config._imageToRender.crop(_section)
    noncrop = config._imageToRender.crop(_nonsection)
    crop = crop.convert("RGBA")
    config.renderImageFull.paste(noncrop, (0, 0), noncrop)
    config.renderImageFull.paste(crop, _sectionDestination, crop)


def _doReMappingBlocks():
    if config.remapImageBlock:
        _reMapBlock("remapImageBlock")

    if config.remapImageBlock2:
        _reMapBlock("remapImageBlock2")

    if config.remapImageBlock3:
        _reMapBlock("remapImageBlock3")

    if config.remapImageBlock4:
        _reMapBlock("remapImageBlock4")

    if config.remapImageBlock5:
        _reMapBlock("remapImageBlock5")

    if config.remapImageBlock6:
        _reMapBlock("remapImageBlock6")

    if config.remapImageBlock7:
        _reMapBlock("remapImageBlock7")

    if config.remapImageBlockShift:
        _reMapBlockShift("remapImageBlockShift")
        if config.remapImageBlockShift2:
            _reMapBlockShift("remapImageBlockShift2")
        if config.remapImageBlockShift3:
            _reMapBlockShift("remapImageBlockShift3")
        if config.remapImageBlockShift4:
            _reMapBlockShift("remapImageBlockShift4")
        if config.remapImageBlockShift5:
            _reMapBlockShift("remapImageBlockShift5")
        if config.remapImageBlockShift6:
            _reMapBlockShift("remapImageBlockShift6")


def _blurringCall():
    if not config.useBlur:
        return
    # config.renderImageFull = config.renderImageFull.filter(ImageFilter.GaussianBlur(radius=config.sectionBlurRadius))
    # config.blurSection = (
    #     config.blurXOffset,
    #     config.blurYOffset,
    #     config.blurXOffset + config.blurSectionWidth,
    #     config.blurYOffset + config.blurSectionHeight,
    # )

    config._render_crop = config.renderImageFull.crop(config.blurSection)
    config._render_destination = (config.blurXOffset, config.blurYOffset)
    config._render_crop = config._render_crop.convert("RGBA")
    config._render_crop = config._render_crop.filter(ImageFilter.GaussianBlur(radius=config.sectionBlurRadius))
    config.renderImageFull.paste(config._render_crop, config._render_destination, config._render_crop)


def _lastOverLay():
    try:
        if config.useLastOverlay:
            config.renderDrawOver.rectangle(config.lastOverlayBox, fill=config.lastOverlayFill, outline=None)
            # config.renderDrawOver.rectangle(config.lastOverlayBox, fill=(255,0,0,255), outline=None)
            if config.lastOverlayBlur > 0:
                config.renderImageFullOverlay = config.renderImageFullOverlay.filter(ImageFilter.GaussianBlur(radius=config.lastOverlayBlur))
            config.renderImageFull.paste(config.renderImageFullOverlay, (0, 0), config.renderImageFullOverlay)
    except Exception as e:
        pieceLogger(f" >> {e}", 1)


def _overallResize():
    if not config.overallResize:
        return
    # Testing a pseudo version of LED matrix display
    # Sharpening kernel
    # kernel = [-1, -1, -1, -1, 9, -1, -1, -1, -1]
    # kernel_filter = ImageFilter.Kernel((3, 3), kernel, scale=1, offset=0)

    iTemp = config.renderImageFull.copy()
    factor = 3
    (width, height) = (iTemp.width * factor, iTemp.height * factor)
    iTemp = iTemp.resize((width, height))
    # Sharpen the image
    # iTemp = iTemp.filter(kernel_filter)
    iTemp = iTemp.filter(ImageFilter.SHARPEN)
    iTemp = iTemp.filter(ImageFilter.SHARPEN)
    config.renderImageFull.paste(iTemp, (0, 0))


def _saveToFileCall():
    if config.outputMode == "gif":
        config.frameCount += 1
        if config.frameCount >= config.frameCountLimit:
            config.imageArrayForSaving.append(config.renderImageFull)
            config.frameCount = 0

        if len(config.imageArrayForSaving) > 500:
            ts = time.time()
            st = datetime.datetime.fromtimestamp(ts).strftime("%Y-%m-%d--%H-%M-%S")
            # name = config.work + "_" + st + "_video.avi"
            # /Users/lamshell/Documents/Dev/RPI/build/
            name = f"{st}.gif"
            config.imageArrayForSaving[0].save(
                name,
                save_all=True,
                append_images=config.imageArrayForSaving[1:],
                optimize=True,
                duration=0.5,
                loop=0,
            )
            config.imageArrayForSaving = []

    if config.saveToFile:
        config.topDirector.checkTime()
        if config.topDirector.advance:
            saveImageToFile()


def _forceBlueGreenSwap(imageToRender):
    if not config.forceBGSwap:
        return
    data = numpy.array(imageToRender)
    try:
        im_rgb = data[:, :, [0, 2, 1, 3]]
    except Exception as e:
        pieceLogger(e, 1)
        im_rgb = data[:, :, [0, 2, 1]]

    data2 = numpy.array(im_rgb)
    imageToRender = Image.fromarray(data2)
    return imageToRender


def _renderDiagnostics():
    if not config.renderDiagnostics:
        return
    config.renderDiagnosticsCall()


def render(
    imageToRender,
    xOffset,
    yOffset,
    w=128,
    h=64,
    nocrop=False,
    overlayBottom=False,
    updateCanvasCall=True,
):
    # global memoryUsage
    # global config, debug

    if config.remapImageBlockShift:
        config._imageToRender = imageToRender.copy()

    # Adding this to account for some issues with pasting in RGB on RGBA ...
    if imageToRender.mode == "RGB":
        imageToRender = imageToRender.convert("RGBA")

    # Render to canvas
    # This needs to be optomized !!!!!!

    if config.forceBGSwap:
        imageToRender = _forceBlueGreenSwap(imageToRender)

    if not config.doRotationLast :
        if config.rotation != 0:
            if config.fullRotation:
                # This rotates the image that is painted i.e. after pasting-in the image sent
                config.renderImageFull = config.renderImageFull.rotate(-config.rotation, expand=False)
            else:
                # This rotates the image sent to be rendered
                imageToRender = imageToRender.rotate(-config.rotation, expand=True)

    if not config.doRotationLast :
        if config.remapImageBlockShift and config.rotation != 0:
            config._imageToRender = config._imageToRender.rotate(-config.rotation, expand=True)
            # imageToRender = ImageChops.offset(imageToRender, -40, 40)

    try:
        if not config.remapImageBlockShift:
            config.renderImageFull.paste(imageToRender, (xOffset, yOffset), imageToRender)

    except Exception as e:
        pieceLogger(e, 1)
        config.renderImageFull.paste(imageToRender, (xOffset, yOffset))

    # config.drawBeforeConversion()
    # config.renderImageFull.paste(config.renderImageFull2)
    # 2026-08-18 this was clearly a mistake made a long time ago .... but now all the pieces depend on it
    # it affects how alpha is rendered - making any alpha a progressive add-to even if the base layer or 
    # alpha is being set each frame -- see the hsl tester ... but helped in certain fading and transition
    # effects - better smoothing sometimes
    if config.convertRenderImageFullToRGB :
        config.renderImageFull = config.renderImageFull.convert("RGB")
    config.renderDraw = ImageDraw.Draw(config.renderImageFull)



    # config.renderImageFull = ImageChops.offset(config.renderImageFull, 40, 40)
    # For planes, only this works - has to do with transparency of repeated pasting of
    # PNG's I think
    # newimage = Image.new('RGBA', config.renderImageFull.size)
    # newimage.paste(config.renderImageFull, (0, 0))
    # config.renderImageFull =  newimage.convert("RGB")

    # enhancer = ImageEnhance.Brightness(config.renderImageFull)
    # config.renderImageFull = enhancer.enhance(.75)

    # color separation filter - not really very interesting on led panels right now
    # _applyColorSep(xOffset, yOffset)
    if config.applyDitherBeforeRemapping:
        _applyDitherFilter(xOffset, yOffset)

    if config.usePixelSort and config.pixelSortRotatesWithImage and random.SystemRandom().random() < config.pixelSortAppearanceProb:
        config.renderImageFull = pixelSort(config.renderImageFull, config)

    if not config.doRotationLast :
        if config.rotation != 0 and (config.rotationTrailing or config.fullRotation):
            config.renderImageFull = config.renderImageFull.rotate(config.rotation)

    # ---- Pixel Sort Type Effect ---- #
    if config.usePixelSort and not config.pixelSortRotatesWithImage and random.SystemRandom().random() < config.pixelSortAppearanceProb:
        config.renderImageFull = pixelSort(config.renderImageFull, config)

    # ---- Remap sections of image to accommodate odd panels ---- #
    _doReMappingBlocks()

    # moving the dithering to after the remapping on account of the shift
    # settings pasting over the dithered renderImageFull 02-27-2026
    if not config.applyDitherBeforeRemapping:
        _applyDitherFilter(xOffset, yOffset)

    # ---- Overall image blurring  ---- #
    _blurringCall()
    _renderDiagnostics()
    _lastOverLay()
    _overallResize()
    _saveToFileCall()

    if updateCanvasCall:
        updateCanvas()

    # mem = int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)/1024/1024
    # if mem > memoryUsage and debug :
    #     memoryUsage = mem
    #     pieceLogger 'Memory usage: %s (mb)' % str(memoryUsage)


# ----------------------------------------- #
# Might be used at some point


def remappingFunctionTemp():
    # Map the one below to the next set of 4
    pix = 16
    colWidth = 128
    for i in range(4):
        row = i
        cropRow = i * 2 + 1

        remapImageBlockSection = (0, cropRow * pix, colWidth, cropRow * pix + pix)
        remapImageBlockDestination = (colWidth, row * 16)
        crop = config.renderImageFull.crop(remapImageBlockSection)
        crop = crop.convert("RGBA")
        config.renderImageFull.paste(crop, remapImageBlockDestination, crop)
        # Move a row "up"

        remapImageBlockSection = (
            0,
            (cropRow - 1) * pix,
            colWidth,
            (cropRow - 1) * pix + pix,
        )
        remapImageBlockDestination = (0, (row) * pix)
        crop = config.renderImageFull.crop(remapImageBlockSection)
        crop = crop.convert("RGBA")
        config.renderImageFull.paste(crop, remapImageBlockDestination, crop)


def drawBeforeConversion():
    return True


def saveImageToFile():
    pieceLogger(" >> Saving image to file", 3)
    currentTime = time.time()
    baseName = config.outPutPath + str(currentTime)
    _temp = config.renderImageFull.copy()
    _img = _temp.crop((config.saveFileCropFromLeft, config.saveFileCropFromTop, config.windowWidth, config.windowHeight))
    _img = _img.convert("RGBA")
    writeImage(baseName, renderImage=_img)


# ----------------------------------------- #
