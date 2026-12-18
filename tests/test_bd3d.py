from fractions import Fraction
from pathlib import Path
import json
import shutil
import subprocess
import tempfile
import unittest

from transcora.core.bd3d import prepare, check_cadence, Cadence, SourceClock, BD_RATE
from transcora.core.toolchain import Toolchain


class BdPreparationTests(unittest.TestCase):
    def test_native_bd_samples_are_preserved_in_both_halves_and_swapped_order(self):
        tools = Toolchain.find()
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp)/'native.mkv'
            subprocess.run([str(tools.ffmpeg), '-v', 'error', '-f', 'lavfi', '-i',
                'testsrc2=s=3840x1080:r=24000/1001', '-frames:v', '3', '-c:v', 'ffv1',
                '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
                '-color_range', 'tv', str(source)], check=True)
            video = json.loads(subprocess.check_output([str(tools.ffprobe), '-v', 'error',
                '-show_streams', '-of', 'json', str(source)]))['streams'][0]
            def hashes(graph):
                return subprocess.check_output([str(tools.ffmpeg), '-v', 'error', '-i', str(source),
                    '-filter_complex', graph, '-map', '[left]', '-map', '[right]',
                    '-fps_mode', 'passthrough', '-c:v', 'rawvideo', '-f', 'framemd5', '-']).decode().splitlines()
            for swap in (False, True):
                config = prepare(video, 'full_sbs', swap)
                expected = ('[0:v]split[a][b];[a]crop=1920:1080:'+str(1920 if swap else 0)+':0[left];'
                            '[b]crop=1920:1080:'+str(0 if swap else 1920)+':0[right]')
                # Ignore clocks: compare every plane of every output half-image.
                samples = lambda rows: [r.rsplit(',', 1)[-1] for r in rows if not r.startswith('#')]
                self.assertEqual(samples(hashes(config.graph)), samples(hashes(expected)))

    def test_720_modes_keep_timeline_and_produce_the_exact_stereo_clock(self):
        from transcora.core.bd3d import output_mode, encoder_args, mux_meta
        tools=Toolchain.find()
        video=dict(index=0,width=128,height=64,r_frame_rate='25/1',avg_frame_rate='25/1',
                   pix_fmt='yuv420p',color_space='bt709',color_primaries='bt709',
                   color_transfer='bt709',color_range='tv')
        for mode in ('720p50','720p5994'):
            width,height,rate=output_mode(mode)
            config=prepare(video,'full_sbs',mode=mode)
            self.assertEqual(config.size,(1280,720))
            self.assertEqual(config.audio_filter,'anull')
            self.assertEqual(config.speed,1)
            graph=config.graph+';[left][right]hstack,showinfo@bd_output=checksum=0[v]'
            result=subprocess.run([str(tools.ffmpeg),'-v','info','-f','lavfi','-i',
                'testsrc2=s=128x64:r=25:d=1','-filter_complex_threads','1','-filter_complex',
                graph,'-map','[v]','-fps_mode','passthrough','-f','null','-'],capture_output=True,text=True,check=True)
            clock=Cadence(rate,str(Fraction(1,rate.numerator)),'bd_output')
            for line in result.stderr.splitlines():clock.line(line)
            count,first=clock.finish()
            self.assertEqual(first,0)
            self.assertAlmostEqual(count/float(rate),1,delta=1/float(rate))
            args=encoder_args(Path('encoder'),Path('left'),Path('right'),Path('base'),Path('mvc'),mode=mode)
            self.assertEqual(args[args.index('-f')+1],str(rate))
            self.assertEqual(args[args.index('-w')+1],'1280')
            meta=mux_meta(Path('base'),Path('mvc'),None,mode=mode)
            self.assertEqual(meta.count('fps='+('50' if mode=='720p50' else '59.94')),2)

    def test_ntsc_average_is_not_slowed_again_when_nominal_rate_is_rounded(self):
        video = dict(index=0, width=3840, height=1080, r_frame_rate='24/1',
                     avg_frame_rate='24000/1001', color_space='bt709', color_primaries='bt709',
                     color_transfer='bt709', color_range='tv', pix_fmt='yuv420p')
        result = prepare(video, 'full_sbs')
        self.assertEqual(result.source_rate, BD_RATE)
        self.assertEqual(result.speed, 1)
        self.assertEqual(result.audio_filter, 'anull')

    def test_cadence_accepts_container_rounding_but_rejects_gaps(self):
        check_cadence([0, .042, .083, .125], BD_RATE, '1/1000')
        with self.assertRaises(ValueError):
            check_cadence([0, .042, .125], BD_RATE, '1/1000')
        with self.assertRaises(ValueError):
            check_cadence([0, float('nan')], BD_RATE, '1/1000')

    def test_stereo_preparation_preserves_every_frame_and_retimes_audio(self):
        tools = Toolchain.find()
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for layout, size in [('full_sbs', '1280x360'), ('half_sbs', '640x360'),
                                 ('full_ou', '640x720'), ('half_ou', '640x360')]:
                for rate in ('24000/1001', '24'):
                    source = folder/'input.mkv'
                    subprocess.run([str(tools.ffmpeg), '-y', '-v', 'error', '-f', 'lavfi', '-i',
                                    f'testsrc2=s={size}:r={rate}', '-frames:v', '6', '-c:v', 'ffv1',
                                    '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709',
                                    str(source)], check=True)
                    info = json.loads(subprocess.check_output([str(tools.ffprobe), '-v', 'error',
                                                              '-show_streams', '-of', 'json', str(source)]))['streams'][0]
                    config = prepare(info, layout)
                    args = [str(tools.ffmpeg), '-y', '-v', 'error', '-filter_complex_threads', '1',
                            '-i', str(source), '-filter_complex', config.graph]
                    for eye in ('left', 'right'):
                        args += ['-map', f'[{eye}]', '-c:v', 'rawvideo', '-pix_fmt', 'yuv420p',
                                 '-fps_mode', 'passthrough', '-f', 'rawvideo', str(folder/(eye+'.yuv'))]
                    subprocess.run(args, check=True)
                    for eye in ('left', 'right'):
                        self.assertEqual((folder/(eye+'.yuv')).stat().st_size, 1920*1080*3//2*6)
                    self.assertEqual(config.speed, Fraction(1000, 1001) if rate == '24' else 1)
                    if rate == '24':
                        audio = subprocess.check_output([str(tools.ffmpeg), '-v', 'error', '-f', 'lavfi',
                            '-i', 'sine=frequency=997:sample_rate=48000:duration=2', '-af',
                            config.audio_filter+',apad,atrim=end_sample=96096', '-ac', '2',
                            '-f', 's24le', '-'])
                        self.assertEqual(len(audio), 96096*2*3)
            invalid = dict(info, r_frame_rate='0/0', avg_frame_rate='0/0')
            with self.assertRaises(ValueError):
                prepare(invalid, 'half_ou')

    def test_valid_variable_source_times_are_accepted_but_missing_or_reversed_are_not(self):
        clock = SourceClock(Fraction(25), '1/1000000')
        for stamp in (7.0, 7.041, 7.079, 7.160, 7.201):
            clock.feed(stamp)
        self.assertEqual(clock.finish(), (5, 7.0))
        self.assertFalse(clock.constant)
        for stamp in (7.201, 7.200, float('nan'), float('inf')):
            with self.assertRaises(ValueError):
                clock.feed(stamp)
        with self.assertRaises(ValueError):
            SourceClock(Fraction(25), '1/1000').line('[showinfo@bd_clock] n: 0 pts: NOPTS pts_time: NOPTS')
        drift = SourceClock(BD_RATE, '1/1000')
        for n in range(100):
            drift.feed(n*.042)
        self.assertEqual(drift.finish()[0], 100)
        self.assertFalse(drift.constant)

    def test_vfr_metadata_and_missing_nominal_rate_do_not_block_preparation(self):
        video = dict(index=0, width=128, height=64, r_frame_rate='25/1',
                     avg_frame_rate='200/11', color_space='bt709', color_primaries='bt709',
                     color_transfer='bt709', color_range='tv', pix_fmt='yuv420p')
        for nominal in ('25/1', '0/0', None):
            config = prepare(dict(video, r_frame_rate=nominal), 'full_sbs')
            self.assertEqual(config.speed, 1)
            self.assertEqual(config.audio_filter, 'anull')

    def test_variable_frame_durations_preserve_timeline_eye_identity_and_exact_output_clock(self):
        tools = Toolchain.find()
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp)/'variable_full_sbs.mkv'
            # Every source pair has a unique luminance per view. Long holds must
            # repeat the same pair, rather than compressing time to frame count.
            raw = b''.join(bytes([40+n*10])*64*64 + bytes([180-n*10])*64*64
                           for n in range(8))
            # raw is planar gray: reshape the two half planes into SBS rows.
            raw = b''.join(raw[n*8192+y*64:n*8192+(y+1)*64] +
                           raw[n*8192+4096+y*64:n*8192+4096+(y+1)*64]
                           for n in range(8) for y in range(64))
            subprocess.run([str(tools.ffmpeg), '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'gray',
                '-s', '128x64', '-r', '25', '-i', 'pipe:0', '-vf',
                "format=yuv420p,settb=1/1000,setpts='7000+N*40+floor(N/3)*40',"
                'setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709:range=limited',
                '-fps_mode', 'passthrough', '-c:v', 'ffv1', str(source)], input=raw, check=True)
            video = json.loads(subprocess.check_output([str(tools.ffprobe), '-v', 'error',
                '-show_streams', '-of', 'json', str(source)]))['streams'][0]
            config = prepare(video, 'full_sbs')
            self.assertEqual(config.speed, 1)
            graph = config.graph.replace(']sidedata=', ']showinfo@bd_clock=checksum=0,sidedata=', 1)
            graph += ';[left][right]hstack,showinfo@bd_output=checksum=0,scale=128:64:flags=neighbor,format=gray[v]'
            result = subprocess.run([str(tools.ffmpeg), '-v', 'info', '-copyts', '-filter_complex_threads', '1',
                '-i', str(source), '-filter_complex', graph, '-map', '[v]', '-fps_mode', 'passthrough',
                '-c:v', 'rawvideo', '-pix_fmt', 'gray', '-f', 'rawvideo', '-'], capture_output=True, check=True)
            original, output = SourceClock(config.source_rate, video['time_base']), Cadence(BD_RATE, '1/24000', 'bd_output')
            for line in result.stderr.decode().splitlines():
                original.line(line)
                output.line(line)
            self.assertEqual(original.finish(), (8, 7.0))
            self.assertFalse(original.constant)
            count, first = output.finish()
            self.assertEqual(first, 0)
            self.assertAlmostEqual(count/float(BD_RATE), .40, delta=1/float(BD_RATE))
            # Independently round source presentation times to target ticks.
            ticks = [round((n*.04+(n//3)*.04)*float(BD_RATE)) for n in range(8)]
            expected = [max(n for n, tick in enumerate(ticks) if tick <= i) for i in range(count)]
            for i, n in enumerate(expected):
                frame = result.stdout[i*8192:(i+1)*8192]
                self.assertAlmostEqual(frame[32*128+32], 40+n*10, delta=2)
                self.assertAlmostEqual(frame[32*128+96], 180-n*10, delta=2)
            self.assertGreater(count, 8)

    def test_conversion_checks_every_source_time_and_keeps_output_pair_clock(self):
        tools = Toolchain.find()
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp)/'source.mkv'
            for rate in ('25', '30', '50', '60000/1001'):
                count = round(float(Fraction(rate)))
                subprocess.run([str(tools.ffmpeg), '-y', '-v', 'error', '-f', 'lavfi', '-i',
                    f'testsrc2=s=640x360:r={rate}', '-frames:v', str(count), '-c:v', 'ffv1',
                    '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', str(source)], check=True)
                video = json.loads(subprocess.check_output([str(tools.ffprobe), '-v', 'error',
                    '-show_streams', '-of', 'json', str(source)]))['streams'][0]
                config = prepare(video, 'full_sbs')
                graph = config.graph.replace(']sidedata=', ']showinfo@bd_clock=checksum=0,sidedata=', 1)
                graph += ';[left][right]hstack,showinfo@bd_output=checksum=0[v]'
                result = subprocess.run([str(tools.ffmpeg), '-v', 'info', '-copyts', '-filter_complex_threads', '1',
                    '-i', str(source), '-filter_complex', graph, '-map', '[v]', '-fps_mode', 'passthrough',
                    '-f', 'null', '-'], capture_output=True, text=True, check=True)
                original = Cadence(config.source_rate, video['time_base'])
                output = Cadence(BD_RATE, '1/24000', 'bd_output')
                for line in result.stderr.splitlines():
                    original.line(line)
                    output.line(line)
                self.assertEqual(original.finish()[0], count)
                self.assertLessEqual(abs(output.finish()[0]/float(BD_RATE)-count/float(Fraction(rate))), 1/float(BD_RATE))
                self.assertEqual(config.audio_filter, 'anull')
                self.assertEqual(config.speed, 1)

    def test_late_gap_missing_time_and_long_term_drift_are_rejected(self):
        clock = Cadence(BD_RATE, '1/24000')
        for n in range(1000):
            clock.feed(float(Fraction(n*1001, 24000)))
        with self.assertRaises(ValueError):
            clock.feed(float(Fraction(1001*1001, 24000)))
        with self.assertRaises(ValueError):
            Cadence(BD_RATE, '1/24000').line('[showinfo@bd_clock] n: 0 pts: NOPTS pts_time: NOPTS')
        drift = Cadence(BD_RATE, '1/1000')
        for n in range(100):
            drift.feed(n*.042)
        with self.assertRaises(ValueError):
            drift.finish()


class AudioLayoutTests(unittest.TestCase):
    def test_unlabelled_mono_stereo_keep_channels_but_surround_is_not_guessed(self):
        from transcora.core.bd3d_export import validate_audio
        validate_audio([{'channels': 1}, {'channels': 2}])
        validate_audio([{'channels': 6, 'channel_layout': '5.1'}, {'channels': 8, 'channel_layout': '7.1'}])
        with self.assertRaises(ValueError):
            validate_audio([{'channels': 6}])
        with self.assertRaises(ValueError):
            validate_audio([{'channels': 2, 'channel_layout': '2.0(other)'}])


class UdfLabelTests(unittest.TestCase):
    def test_default_long_title_fits_label_and_matches_output_filename(self):
        from transcora.core.naming import default_disc_title, reserve_output
        from transcora.core.model import Options
        source = Path('Ä'*100+'_full_sbs.mkv')
        title = default_disc_title(source)
        self.assertEqual(title, 'Ä'*62)
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(reserve_output(source, Path(tmp), Options(target='bd3d', container='iso'), '', set()).stem, title)

    def test_labels_preserve_unicode_and_short_identifiers_end_on_character_boundaries(self):
        from transcora.core.udf import label_field, dstring
        for value in ('Unser Film', 'ÄÖÜ', 'Mein 3D Film – ÄÖÜ', 'T'*62):
            data = label_field(value, 128)
            self.assertEqual(len(data), 128)
            self.assertEqual(dstring(data[:data[-1]]), value)
            short = label_field(value, 32, shorten=True)
            self.assertTrue(value.startswith(dstring(short[:short[-1]])))
            self.assertEqual(len(short), 32)
        with self.assertRaises(ValueError):
            label_field('T'*200, 128)


class MvcMetadataTests(unittest.TestCase):
    def test_mux_hrd_duplication_is_normalized_but_other_parameter_changes_are_kept(self):
        from transcora.core.mvc import comparable_parameter
        fixtures = [(
            '27640029ac2d140780227e5c05a808080a000007d200017701c0c0000a67540001db575ef7c140',
            '27640029ac2d140780227e5c05a808080a000007d200017701c0c0000a67540001db575ef7c6060000533aa0000edabaf7be14'), (
            '2f8000294b0b4501e0089f97016a020202800001f480005dc0703000022ade8000630f57bdf0554b5ca61522',
            '2f8000294b0b4501e0089f97016a020202800001f480005dc0703000022ade8000630f57bdf18180001156f40003187abdef8554b5ca615220')]
        for before, after in fixtures:
            original, muxed = bytes.fromhex(before), bytes.fromhex(after)
            self.assertEqual(comparable_parameter(original), comparable_parameter(muxed))
            changed = muxed[:3]+bytes([muxed[3]^1])+muxed[4:]  # level
            self.assertNotEqual(comparable_parameter(original), comparable_parameter(changed))
        with self.assertRaises(ValueError):
            comparable_parameter(bytes.fromhex(fixtures[0][1].replace('0000533aa', '0000533ab')))

    def test_coded_comparison_accepts_mux_headers_but_catches_picture_and_parameter_changes(self):
        from transcora.core.mvc import coded_fingerprint
        prefix = b'\x00\x00\x01'
        sps = bytes.fromhex('27640029ac2d140780227e5c05a808080a000007d200017701c0c0000a67540001db575ef7c140')
        pps, picture = bytes.fromhex('28ee3cb0'), b'\x65picture\x80'
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'video.avc'
            def fingerprint(nals, start=prefix):
                path.write_bytes(b''.join(start+n for n in nals))
                return coded_fingerprint(path)
            expected = fingerprint([sps, pps, picture])
            self.assertEqual(expected, fingerprint([b'\x09\xf0', sps, pps, sps, b'\x06SEI\x80', picture], b'\x00'+prefix))
            self.assertEqual(expected, fingerprint([b'\x18\x30', sps, pps, picture]))
            self.assertNotEqual(expected, fingerprint([sps, pps, picture.replace(b'picture', b'changed')]))
            self.assertNotEqual(expected, fingerprint([sps.replace(b'\x29', b'\x28', 1), pps, picture]))
            self.assertNotEqual(expected, fingerprint([sps, pps, picture, picture]))
            a, b = b'\x41A\x80', b'\x41B\x80'
            self.assertNotEqual(fingerprint([sps, pps, a, b]), fingerprint([sps, pps, b, a]))
            other = sps.replace(b'\x29', b'\x28', 1)
            self.assertNotEqual(fingerprint([sps, pps, a, other, b]),
                                fingerprint([other, pps, a, sps, b]))
            with self.assertRaises(ValueError):
                fingerprint([sps, pps])

    def test_stream_rewrite_is_bounded_idempotent_and_preserves_slices(self):
        from transcora.core.mvc import annex_nals, tag_generated_stream, tag_sps
        import io
        sps = bytes.fromhex('27640029ac2d140780227e5c05a8101012000007d200017701c0c0000a67540001db575ef7c140')
        prefix = b'\x00\x00\x00\x01'
        nal = b'\x65' + b'abcdefgh'*200
        original = prefix+sps+prefix+nal+b'\x00\x00\x01'+sps
        for chunk_size in (1, 2, 3, 7, 101):
            self.assertEqual(b''.join(p+n for p, n in annex_nals(io.BytesIO(original), chunk_size=chunk_size)), original)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'video.avc'
            path.write_bytes(original)
            self.assertEqual(tag_generated_stream(path), 2)
            expected = prefix+tag_sps(sps)+prefix+nal+b'\x00\x00\x01'+tag_sps(sps)
            self.assertEqual(path.read_bytes(), expected)
            tag_generated_stream(path)
            self.assertEqual(path.read_bytes(), expected)
            path.write_bytes(prefix+nal)
            with self.assertRaises(ValueError):
                tag_generated_stream(path)
            self.assertEqual(path.read_bytes(), prefix+nal)

    def test_generated_sps_and_subset_sps_keep_every_other_bit(self):
        from transcora.core.mvc import tag_sps, signal_bounds
        # Actual parameter sets from the SHA-pinned FRIM 1.31 software proof.
        fixtures = [
            '27640029ac2d140780227e5c05a8101012000007d200017701c0c0000a67540001db575ef7c140',
            '2f8000294b0b4501e0089f97016a040404800001f480005dc0703000022ade8000630f57bdf0554b5ca61522',
        ]
        for fixture in fixtures:
            original = bytes.fromhex(fixture)
            tagged = tag_sps(original)
            before, start, end = signal_bounds(original[1:])
            after, new_start, new_end = signal_bounds(tagged[1:])
            self.assertEqual(before.bits[:start], after.bits[:new_start])
            self.assertEqual(before.bits[end:].rstrip('0'), after.bits[new_end:].rstrip('0'))
            self.assertEqual(after.bits[new_start:new_end], '110101'+'00000001'*3)
            self.assertEqual(tag_sps(tagged), tagged)
        # Coded pictures and view-extension NALs must remain exactly identical.
        for nal in [b'\x65\x00\x00\x03\x00\x12', b'\x74\x81\x23\x45']:
            self.assertEqual(tag_sps(nal), nal)
