#include "Utils/CursorRouting.h"

#include <cassert>

int main()
{
	using namespace gamescope;

	assert( !CursorShouldBeComposited( 1, false, true, true, false ) );
	assert( CursorShouldBeComposited( 2, false, true, true, false ) );
	assert( CursorShouldBeComposited( 1, true, true, true, false ) );
	assert( CursorShouldBeComposited( 1, false, true, false, false ) );
	assert( !CursorShouldBeComposited( 0, true, true, false, true ) );

	assert( !CursorShouldBeForwardedToHost( 2, false ) );
	assert( !CursorShouldBeForwardedToHost( 2, true ) );
	assert( CursorShouldBeForwardedToHost( 1, false ) );

	assert( !CursorImageShouldBePainted( true, false ) );
	assert( !CursorImageShouldBePainted( false, true ) );
	assert( CursorImageShouldBePainted( false, false ) );

	assert( CursorUsesDesiredSize( false, false, false ) );
	assert( !CursorUsesDesiredSize( true, false, false ) );
	assert( CursorUsesDesiredSize( true, false, true ) );
	assert( !CursorUsesDesiredSize( true, true, true ) );

	assert( CursorLayerAppliesHotspot( false ) );
	assert( !CursorLayerAppliesHotspot( true ) );
	assert( CursorLayerPosition( 1200.0f, 16, 1.0f, false ) == 1184.0f );
	assert( CursorLayerPosition( 1200.0f, 16, 1.5f, false ) == 1176.0f );
	assert( CursorLayerPosition( 1200.0f, 0, 1.5f, false ) == 1200.0f );
	assert( CursorLayerPosition( 1200.0f, 16, 1.5f, true ) == 1200.0f );
}
