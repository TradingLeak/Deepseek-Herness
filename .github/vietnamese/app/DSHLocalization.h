//
//  DSHLocalization.h
//  DSH
//
//  English source strings are the keys.  The bundle supplies Vietnamese from
//  vi.lproj/Localizable.strings and falls back to the key for other locales or
//  strings that have not been translated yet.
//

#import <Foundation/Foundation.h>

NS_ASSUME_NONNULL_BEGIN

static inline NSString *DSHLocalized(NSString * _Nullable key) {
    if (key == nil)
        return @"";
    return [NSBundle.mainBundle localizedStringForKey:key value:key table:nil];
}

NS_ASSUME_NONNULL_END
