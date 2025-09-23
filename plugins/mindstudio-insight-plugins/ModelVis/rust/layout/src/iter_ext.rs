use std::iter::Rev;

pub(crate) enum ConditionalRev<I> {
    Original(I),
    Reversed(Rev<I>),
}

impl<I: DoubleEndedIterator> Iterator for ConditionalRev<I> {
    type Item = I::Item;

    fn next(&mut self) -> Option<Self::Item> {
        match self {
            ConditionalRev::Original(iter) => iter.next(),
            ConditionalRev::Reversed(rev_iter) => rev_iter.next(),
        }
    }

    fn size_hint(&self) -> (usize, Option<usize>) {
        match self {
            ConditionalRev::Original(iter) => iter.size_hint(),
            ConditionalRev::Reversed(rev_iter) => rev_iter.size_hint(),
        }
    }
}

pub(crate) trait RevIfExt: Iterator {
    fn rev_if(self, condition: bool) -> ConditionalRev<Self>
    where
        Self: Sized + DoubleEndedIterator,
    {
        match condition {
            true => ConditionalRev::Reversed(self.rev()),
            false => ConditionalRev::Original(self),
        }
    }
}

impl<I: Iterator> RevIfExt for I {}
