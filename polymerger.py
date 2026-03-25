import struct
import os
from colorama import Fore

white = Fore.LIGHTWHITE_EX
green = Fore.LIGHTGREEN_EX
yellow = Fore.LIGHTYELLOW_EX
blue = Fore.LIGHTBLUE_EX
darkCyan = Fore.CYAN
cyan = Fore.LIGHTCYAN_EX

nesting = ["moov", "trak", "mdia", "minf", "stbl"]


def littleNum(v: int, length: int) -> bytes:
    return v.to_bytes(length, "little", signed=False)


def bigNum(v: int, length: int) -> bytes:
    return v.to_bytes(length, "big", signed=False)


class PolyMerger:
    def __init__(self):
        self.png = ""
        self.mp4 = ""
        self.html = ""

    def setPNG(self, png: str):
        if png.endswith(".png"):
            self.png = png
        else:
            self.png = f"{png}.png"

    def setMP4(self, mp4: str):
        if mp4.endswith(".mp4"):
            self.mp4 = mp4
        else:
            self.mp4 = f"{mp4}.mp4"

    def setHTML(self, html: str):
        if html.endswith(".html"):
            self.html = html
        else:
            self.html = f"{html}.html"

    def mergeFiles(self, polyName):
        print(f"{white}merging files: \n> {self.png}\n> {self.mp4}\n> {self.html}\n")
        pngFile = open(self.png, "rb")
        mp4File = open(self.mp4, "rb")
        htmlFile = open(self.html, "rb")
        polyFile = open(f"{polyName}.poly", "wb")
        polyFile.flush()

        print(f"{green}[i] writing .ico file header")
        # .ico signature
        polyFile.write(littleNum(0, 2))
        polyFile.write(littleNum(1, 2))
        # image count
        polyFile.write(littleNum(1, 2))

        # padding
        polyFile.write(bigNum(0, 8))

        print(f"{green}[i] writing .png file references")
        # image data references
        pngSize = os.path.getsize(self.png)
        polyFile.write(littleNum(pngSize, 4))
        polyFile.write(littleNum(0xea7fa5f0, 4))  # temporary png offset

        # atom padding
        polyFile.write(bigNum(0, 234))

        print(f"{cyan}[v] finding all \"stco\" and \"co64\" atoms...")
        # find all "stco" and "co64" atoms and store their file offsets
        STCOs = []
        CO64s = []
        offset = 0
        while 1:
            mp4File.seek(offset)
            header = mp4File.read(8)
            if len(header) < 8:
                break
            size, atomType = struct.unpack(">I4s", header)
            atomType = atomType.decode()

            foundAtom = False
            if atomType == "stco":
                STCOs.append(offset)
                foundAtom = True
            if atomType == "co64":
                CO64s.append(offset)
                foundAtom = True

            print(f"{blue if foundAtom else darkCyan}- [v] found \"{atomType}\" atom at {hex(offset)}")

            if nesting.__contains__(atomType):
                offset += 8
            else:
                offset += size

        print(f"{cyan}[v] appending .mp4 \"ftyp\" atom")
        # append the "ftyp" atom
        mp4File.seek(0)
        ftypSize = struct.unpack(">I", mp4File.read(4))[0]
        polyFile.write(bigNum(ftypSize, 4))
        polyFile.write(mp4File.read(ftypSize - 4))

        print(f"{yellow}[h] appending .html file")
        # write "skip" atom values
        htmlAtomSize = os.path.getsize(self.html) + 8 + 31
        polyFile.write(bigNum(htmlAtomSize, 4))
        polyFile.write(b"skip")
        # append the html file
        polyFile.write(htmlFile.read())
        polyFile.write(b"<script>window.stop();</script>")

        print(f"{cyan}[v] appending .mp4 file")
        # append the rest of the mp4 video
        mp4File.seek(ftypSize)
        polyFile.write(mp4File.read())

        print(f"{cyan}[v] fixing \"stco\" and \"co64\" offsets")
        # fix pointer offsets
        error = 0x100 + htmlAtomSize
        # fix "stco" offsets
        for fileOffset in STCOs:
            polyFile.seek(fileOffset + 16 + error)
            mp4File.seek(fileOffset)

            size = struct.unpack(">I", mp4File.read(4))[0]
            mp4File.seek(fileOffset + 16)

            count = 16
            while 1:
                o = struct.unpack(">I", mp4File.read(4))[0]
                polyFile.write(bigNum(o + error, 4))
                count += 4
                if count == size:
                    break
        # fix "co64" offsets
        for fileOffset in CO64s:
            polyFile.seek(fileOffset + 16 + error)
            mp4File.seek(fileOffset)

            size = struct.unpack(">I", mp4File.read(4))[0]
            mp4File.seek(fileOffset + 16)

            count = 16
            while 1:
                o = struct.unpack(">Q", mp4File.read(8))[0]
                polyFile.write(bigNum(o + error, 8))
                count += 8
                if count == size:
                    break

        print(f"{green}[i] appending .png file")
        # move to the end of the file
        polyFile.seek(0, 2)
        # write the "skip" atom values
        polyFile.write(bigNum(pngSize + 8, 4))
        polyFile.write(b"skip")
        # get the png file offset
        pngOffset = polyFile.tell()
        # append the png
        polyFile.write(pngFile.read())

        print(f"{green}[i] writing .png data offset")
        # write the offset to the image into the .ico header
        polyFile.seek(0x12)
        polyFile.write(littleNum(pngOffset, 4))

        pngFile.close()
        mp4File.close()
        htmlFile.close()
        polyFile.close()
