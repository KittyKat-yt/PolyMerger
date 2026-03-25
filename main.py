from polymerger import PolyMerger

merger = PolyMerger()

merger.setPNG("pngFile")
merger.setMP4("mp4File")
merger.setHTML("htmlFile")

merger.mergeFiles("polyFile")
