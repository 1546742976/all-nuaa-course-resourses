#include <stdio.h>

int main()
{
	int i=1;
	double Pi=0,a,b,n;
	a=(double)1/(2*i-1);
	b=(double)1/1000000;
	Pi=1;
	for(i=2;a>=b;i++){
		if(i%2==0){
			n=-1;
		}else{
			n=1;
			}
		a=(double)1/(2*i-1);
		Pi=Pi+n*a;
	} 
	printf("Pi = %f",4*Pi);
	return 0;
}
