// Merge a screen recording and a voice-over into one MP4 without ffmpeg: swift tools/merge_av.swift screen.mov voice.mp3 out.mp4
import AVFoundation
import Foundation

let args = CommandLine.arguments
guard args.count == 4 else { print("usage: merge_av.swift video audio out.mp4"); exit(1) }
let video = AVURLAsset(url: URL(fileURLWithPath: args[1]))
let audio = AVURLAsset(url: URL(fileURLWithPath: args[2]))
let out = URL(fileURLWithPath: args[3])
try? FileManager.default.removeItem(at: out)

let sem = DispatchSemaphore(value: 0)
Task {
    do {
        let comp = AVMutableComposition()
        let vTrack = try await video.loadTracks(withMediaType: .video).first!
        let vDur = try await video.load(.duration)
        let aTrack = try await audio.loadTracks(withMediaType: .audio).first!
        let aDur = try await audio.load(.duration)
        let cv = comp.addMutableTrack(withMediaType: .video, preferredTrackID: kCMPersistentTrackID_Invalid)!
        try cv.insertTimeRange(CMTimeRange(start: .zero, duration: vDur), of: vTrack, at: .zero)
        cv.preferredTransform = try await vTrack.load(.preferredTransform)
        let ca = comp.addMutableTrack(withMediaType: .audio, preferredTrackID: kCMPersistentTrackID_Invalid)!
        let keep = CMTimeMinimum(aDur, vDur)
        try ca.insertTimeRange(CMTimeRange(start: .zero, duration: keep), of: aTrack, at: .zero)
        guard let session = AVAssetExportSession(asset: comp, presetName: AVAssetExportPresetHighestQuality) else { print("no export session"); exit(1) }
        session.outputURL = out
        session.outputFileType = .mp4
        await session.export()
        print(session.status == .completed ? "ok: \(out.path)" : "failed: \(String(describing: session.error))")
    } catch { print("error: \(error)") }
    sem.signal()
}
sem.wait()
