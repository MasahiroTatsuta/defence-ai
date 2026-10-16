import Foundation
import AVFoundation
import AppKit

let source = URL(fileURLWithPath: CommandLine.arguments[1])
let output = URL(fileURLWithPath: CommandLine.arguments[2])
try FileManager.default.createDirectory(at: output, withIntermediateDirectories: true)
let files = try FileManager.default.contentsOfDirectory(at: source, includingPropertiesForKeys: nil)
    .filter { $0.pathExtension == "mov" }.sorted { $0.lastPathComponent < $1.lastPathComponent }
var manifest: [[String: Any]] = []
for (index, file) in files.enumerated() {
    let asset = AVURLAsset(url: file)
    let duration = CMTimeGetSeconds(asset.duration)
    let generator = AVAssetImageGenerator(asset: asset)
    generator.appliesPreferredTrackTransform = true
    let times = [0.0, duration * 0.5, max(0.0, duration - 0.1)]
    let sheet = NSImage(size: NSSize(width: 1920, height: 1140))
    sheet.lockFocus()
    NSColor.white.setFill(); NSRect(x: 0, y: 0, width: 1920, height: 1140).fill()
    var frames: [[String: Any]] = []
    for (n, second) in times.enumerated() {
        var actual = CMTime.zero
        let cg = try generator.copyCGImage(at: CMTime(seconds: second, preferredTimescale: 600), actualTime: &actual)
        let image = NSImage(cgImage: cg, size: NSSize(width: cg.width, height: cg.height))
        let y = Double(2-n) * 380.0
        let ratio = min(1860.0/Double(cg.width), 350.0/Double(cg.height))
        let w = Double(cg.width)*ratio, h = Double(cg.height)*ratio
        image.draw(in: NSRect(x: (1920-w)/2, y: y, width: w, height: h))
        let label = "\(file.lastPathComponent)  \(String(format: "%.3f", second)) sec (actual \(String(format: "%.3f", CMTimeGetSeconds(actual))))"
        label.draw(at: NSPoint(x: 15, y: y+354), withAttributes: [.font: NSFont.systemFont(ofSize: 17), .foregroundColor: NSColor.black])
        frames.append(["requested_seconds": second, "actual_seconds": CMTimeGetSeconds(actual)])
    }
    sheet.unlockFocus()
    let name = String(format: "video_%02d.png",index+1)
    let bitmap = NSBitmapImageRep(data: sheet.tiffRepresentation!)!
    try bitmap.representation(using: .png, properties: [:])!.write(to: output.appendingPathComponent(name))
    manifest.append(["source":file.lastPathComponent,"duration_seconds":duration,
        "audio_tracks":asset.tracks(withMediaType: .audio).count,"sheet":name,"frames":frames,
        "coverage":"start/middle/end visual samples; not full video or audio transcription"])
}
let data = try JSONSerialization.data(withJSONObject: manifest,options: [.prettyPrinted,.sortedKeys])
try data.write(to: output.deletingLastPathComponent().appendingPathComponent("video_manifest.json"))
print("Video samples prepared: \(manifest.count)")
