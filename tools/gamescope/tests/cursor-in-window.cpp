#include "cursor_in_window.h"

#include <cassert>
#include <cmath>

int main()
{
	assert( cursor_in_window( 0, 0, false ) == 0 );
	assert( cursor_in_window( 640, 0, false ) == 640 );
	assert( cursor_in_window( 290, 290, false ) == 0 );
	assert( cursor_in_window( 930, 290, false ) == 640 );
	assert( cursor_in_window( 10, -40, false ) == 50 );
	assert( cursor_in_window( 640, 290, true ) == 640 );

	const int origins[] = { 0, 290, -40 };
	for ( int origin : origins )
	{
		for ( int position = origin; position <= origin + 900; position += 75 )
		{
			const int inside = cursor_in_window( position, origin, false );
			const float scale = 1.5f, offset = 285.0f;
			assert( cursor_on_output( inside, 900, scale, offset, false ) == inside * scale + offset );
			const float picture = offset + zoom_shift( 900, inside, scale );
			const float arrow = cursor_on_output( inside, 900, scale, offset, true );
			assert( arrow == picture + inside * scale );
			assert( arrow == 450 * scale + offset );
		}
	}

	{
		const window_scale_sizes_t sx = window_scale_sizes( true, 1600, 1280, 0 );
		const window_scale_sizes_t sy = window_scale_sizes( true, 720, 720, 0 );
		assert( sx.pictureSize == 1280 && sx.zoomInputSize == 1600 );
		assert( sy.pictureSize == 720 && sy.zoomInputSize == 720 );

		const float baseScale = 1.5f;
		const float baseOffset = ( 2400 - sx.pictureSize * baseScale ) / 2.0f;
		const float inputScale = window_input_scale( baseScale, sx.rawPictureSize, sx.rawInputSize );
		assert( baseOffset == 240.0f );
		assert( std::fabs( inputScale - 1.2f ) < 1e-6f );

		for ( int outX = 240; outX <= 2160; outX += 120 )
		{
			const float winX = output_to_window_input( float( outX ), -baseOffset, 1.0f / inputScale );
			const int rx = int( winX + 0.5f );
			const float cursorX = cursor_on_output( rx, sx.zoomInputSize, inputScale, baseOffset, false );
			assert( std::fabs( cursorX - float( outX ) ) < 1e-3f );
		}
		assert( std::fabs( output_to_window_input( 1200.0f, -baseOffset, 1.0f / inputScale ) - 800.0f ) < 1e-4f );

		const float zoomBaseScale = 3.0f;
		const float zoomBaseOffset = ( 2400 - sx.pictureSize * zoomBaseScale ) / 2.0f;
		const float zoomInputScale = window_input_scale( zoomBaseScale, sx.rawPictureSize, sx.rawInputSize );
		for ( int winX = 0; winX <= 1600; winX += 200 )
		{
			const float shiftedOffset = zoomBaseOffset + zoom_shift( sx.zoomInputSize, winX, zoomInputScale );
			const float bufX = winX * ( 1280.0f / 1600.0f );
			const float picOutX = shiftedOffset + bufX * zoomBaseScale;
			const float cursorOutX = cursor_on_output( winX, sx.zoomInputSize, zoomInputScale, zoomBaseOffset, true );
			const float clickWinX = output_to_window_input( cursorOutX, -shiftedOffset, 1.0f / zoomInputScale );
			assert( std::fabs( picOutX - cursorOutX ) < 1e-3f );
			assert( std::fabs( clickWinX - float( winX ) ) < 1e-3f );
		}
	}

	{
		const window_scale_sizes_t sx = window_scale_sizes( true, 1920, 1280, 0 );
		const float baseScale = 1.5f;
		const float inputScale = window_input_scale( baseScale, sx.rawPictureSize, sx.rawInputSize );
		assert( std::fabs( inputScale - 1.0f ) < 1e-6f );
		assert( std::fabs( output_to_window_input( 1440.0f, 0.0f, 1.0f / inputScale ) - 1440.0f ) < 1e-4f );
		assert( std::fabs( cursor_on_output( 1440, sx.zoomInputSize, inputScale, 0.0f, false ) - 1440.0f ) < 1e-4f );
	}

	{
		const window_scale_sizes_t sx = window_scale_sizes( true, 1280, 3840, 0 );
		const float baseScale = 1280.0f / 3840.0f;
		const float inputScale = window_input_scale( baseScale, sx.rawPictureSize, sx.rawInputSize );
		assert( std::fabs( inputScale - 1.0f ) < 1e-6f );
		assert( std::fabs( output_to_window_input( 960.0f, 0.0f, 1.0f / inputScale ) - 960.0f ) < 1e-4f );
		assert( std::fabs( cursor_on_output( 960, sx.zoomInputSize, inputScale, 0.0f, false ) - 960.0f ) < 1e-4f );
	}

	{
		const window_scale_sizes_t dropdown = window_scale_sizes( true, 1280, 1280, 1400 );
		assert( dropdown.pictureSize == 1400 && dropdown.zoomInputSize == 1400 );

		const window_scale_sizes_t xdg = window_scale_sizes( false, 0, 1280, 0 );
		assert( xdg.pictureSize == 1280 && xdg.zoomInputSize == 1280 );
		assert( window_input_scale( 1.5f, xdg.rawPictureSize, xdg.rawInputSize ) == 1.5f );
	}

	assert( surface_input_extent( true, 1600, 720, true, 1280, 720, 1280, 720 ) == std::make_pair( 1600, 720 ) );
	assert( surface_input_extent( true, 1280, 720, true, 3840, 2160, 1280, 720 ) == std::make_pair( 1280, 720 ) );
	assert( surface_input_extent( true, 1600, 720, true, 0, 0, 1280, 720 ) == std::make_pair( 1600, 720 ) );
	assert( surface_input_extent( false, 0, 0, true, 1280, 720, 1920, 1080 ) == std::make_pair( 1280, 720 ) );
	assert( surface_input_extent( false, 0, 0, false, 0, 0, 1920, 1080 ) == std::make_pair( 1920, 1080 ) );
}
